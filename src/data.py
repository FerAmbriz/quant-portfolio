"""Ingesta y validación de datos (Yahoo Finance chart API, sin clave).

Cachea JSON crudo con timestamp de descarga; precios ajustados (adjclose)
incorporan dividendos y splits. Sin look-ahead: solo datos hasta la fecha
de descarga; cada corrida registra la fecha de corte.
"""
from __future__ import annotations

import json
import time
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
CLEAN = ROOT / "data" / "clean"


def _fetch_one(ticker: str, start: str) -> dict:
    p1 = int(pd.Timestamp(start, tz="UTC").timestamp())
    p2 = int(time.time())
    q = urllib.parse.urlencode(
        {"period1": p1, "period2": p2, "interval": "1d", "events": "div,splits"}
    )
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(ticker)}?{q}"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read())


def fetch_ticker(ticker: str, start: str, max_age_hours: float = 20.0) -> pd.DataFrame:
    """Descarga o cache; df.attrs['source'] registra el origen real:
    'yahoo_fresh' | 'cache' | 'cache_fallback' (descarga fallida). El
    fallback NO reescribe el cache: su timestamp debe seguir delatando
    la antiguedad real del dato."""
    RAW.mkdir(parents=True, exist_ok=True)
    cache = RAW / f"{ticker.replace('^', '_')}.json"
    payload = None
    source = None
    if cache.exists():
        age_h = (time.time() - cache.stat().st_mtime) / 3600
        if age_h < max_age_hours:
            payload = json.loads(cache.read_text())
            source = "cache"
    if payload is None:
        last_err = None
        for attempt in range(4):  # backoff ante rate-limit
            try:
                payload = _fetch_one(ticker, start)
                break
            except Exception as e:  # noqa: BLE001
                last_err = e
                time.sleep(2 ** attempt * 2)
        if payload is None:
            if cache.exists():  # usar cache viejo antes que fallar
                payload = json.loads(cache.read_text())
                source = "cache_fallback"
            else:
                raise RuntimeError(f"Sin datos para {ticker}: {last_err}")
        else:
            source = "yahoo_fresh"
            cache.write_text(json.dumps(payload))
    res = payload["chart"]["result"][0]
    ts = pd.to_datetime(res["timestamp"], unit="s", utc=True).tz_convert("America/New_York").normalize().tz_localize(None)
    quote = res["indicators"]["quote"][0]
    adj = res["indicators"].get("adjclose", [{}])[0].get("adjclose")
    df = pd.DataFrame(
        {
            "open": quote.get("open"), "high": quote.get("high"),
            "low": quote.get("low"), "close": quote.get("close"),
            "volume": quote.get("volume"),
            "adjclose": adj if adj is not None else quote.get("close"),
        },
        index=ts,
    )
    df.index.name = "date"
    out = df[~df.index.duplicated(keep="last")].sort_index()
    out.attrs["source"] = source
    return out


def universe_tickers(cfg: dict, mode: str | None = None) -> list[str]:
    """Tickers del universo `mode` (default cfg['universe_mode']).

    v2 fase 1: 'combined' = 18 ETFs + 28 acciones (v1); 'etf_clean' =
    18 ETFs sin acciones. Configs viejos sin 'universes' caen al alias
    legado etfs+stocks."""
    mode = mode or cfg.get("universe_mode", "combined")
    universes = cfg.get("universes") or {}
    if mode in universes:
        u = universes[mode]
        return list(u.get("etfs", [])) + list(u.get("stocks", []))
    if mode == "combined":
        return list(cfg["etfs"]) + list(cfg["stocks"])
    raise ValueError(f"Universo desconocido: {mode!r} "
                     f"(disponibles: {sorted(universes) or ['combined']})")


def etf_tickers(cfg: dict) -> set[str]:
    """Todos los tickers ETF de cualquier universo (para topes por tipo)."""
    out = set(cfg.get("etfs", []))
    for u in (cfg.get("universes") or {}).values():
        out.update(u.get("etfs", []))
    return out


def alignment_summary(prices: pd.DataFrame) -> dict:
    """Cobertura/alineación del panel: filas completas (todos los activos
    con precio), inicio común y cobertura por ticker dentro del span.
    Función pura (testeable sin red)."""
    complete = prices.dropna(how="any")
    per_ticker = {}
    for t in prices.columns:
        col = prices[t]
        first, last = col.first_valid_index(), col.last_valid_index()
        span = col.loc[first:last] if first is not None else col
        per_ticker[t] = {
            "rows": int(col.notna().sum()),
            "first": str(first.date()) if first is not None else None,
            "last": str(last.date()) if last is not None else None,
            "coverage_in_span": float(span.notna().mean()) if len(span) else 0.0,
        }
    return {
        "n_tickers": int(prices.shape[1]),
        "n_rows_panel": int(len(prices)),
        "n_rows_complete": int(len(complete)),
        "common_start": str(complete.index.min().date()) if len(complete) else None,
        "common_end": str(complete.index.max().date()) if len(complete) else None,
        "per_ticker": per_ticker,
    }


def trim_incomplete_tail(prices: pd.DataFrame) -> pd.DataFrame:
    """Recorta barras finales incompletas (algún ticker sin precio).

    Cubre la barra del día en curso antes del cierre y, sobre todo,
    cachés de distinta antigüedad: si un ticker se descargó después e
    incluye un día que los demás aún no tienen, ese día no puede entrar
    al panel (dropna por columna vaciaría el universo)."""
    out = prices
    while len(out) and out.iloc[-1].isna().any():
        out = out.iloc[:-1]
    return out


def load_universe(cfg: dict, mode: str | None = None,
                  max_age_hours: float = 20.0) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, dict]:
    """Devuelve (precios ajustados, precios cierre, contexto, reporte).

    `mode` selecciona el universo (v2 fase 1); el reporte incluye
    universe_mode, tickers y alignment (cobertura/alineación). Los CSV
    limpios de 'combined' conservan los nombres v1; otros modos llevan
    sufijo para no pisar el panel principal."""
    mode = mode or cfg.get("universe_mode", "combined")
    tickers = universe_tickers(cfg, mode)
    adj, close, report = {}, {}, {}
    for t in tickers:
        df = fetch_ticker(t, cfg["history_start"],
                          max_age_hours=max_age_hours)
        adj[t], close[t] = df["adjclose"], df["close"]
        r = df["adjclose"].pct_change()
        report[t] = {
            "source": df.attrs.get("source"),
            "rows": int(df["adjclose"].notna().sum()),
            "first": str(df["adjclose"].first_valid_index().date()),
            "last": str(df["adjclose"].last_valid_index().date()),
            "missing_in_span": int(df["adjclose"].loc[df["adjclose"].first_valid_index():].isna().sum()),
            "outliers_abs_ret_gt_35pct": int((r.abs() > 0.35).sum()),
            "nonpositive_prices": int((df["adjclose"] <= 0).sum()),
        }
        time.sleep(0.15)
    prices = pd.DataFrame(adj).sort_index()
    prices = trim_incomplete_tail(prices)
    closes = pd.DataFrame(close).sort_index().reindex(prices.index)
    ctx = {}
    for t in cfg["context_series"]:
        try:
            df_ctx = fetch_ticker(t, cfg["history_start"],
                                  max_age_hours=max_age_hours)
            ctx[t] = df_ctx["close"]
            report[t] = {"source": df_ctx.attrs.get("source")}
        except Exception as e:  # noqa: BLE001
            report[t] = {"error": str(e)}
    context = pd.DataFrame(ctx).sort_index()
    CLEAN.mkdir(parents=True, exist_ok=True)
    suffix = "" if mode == "combined" else f"_{mode}"
    prices.to_csv(CLEAN / f"adjclose{suffix}.csv")
    closes.to_csv(CLEAN / f"close{suffix}.csv")
    context.to_csv(CLEAN / "context.csv")
    fuentes = [r.get("source") for r in report.values() if r.get("source")]
    meta = {
        "fetched_at_utc": datetime.now(timezone.utc).isoformat(),
        "as_of": str(prices.index.max().date()),
        "universe_mode": mode,
        "tickers": tickers,
        "alignment": alignment_summary(prices),
        "validation": report,
        # origen real por serie (fresh vs cache vs fallback tras fallo)
        "data_sources": {
            s: fuentes.count(s)
            for s in ("yahoo_fresh", "cache", "cache_fallback")},
        "cache_fallback_tickers": sorted(
            t for t, r in report.items()
            if r.get("source") == "cache_fallback"),
        "max_age_hours": max_age_hours,
    }
    (CLEAN / f"fetch_meta{suffix}.json").write_text(json.dumps(meta, indent=1))
    return prices, closes, context, meta


def daily_returns(prices: pd.DataFrame) -> pd.DataFrame:
    return prices.pct_change().replace([np.inf, -np.inf], np.nan)
