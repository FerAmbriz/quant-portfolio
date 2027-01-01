#!/usr/bin/env python3
"""Exporta las salidas del pipeline a frontend/data/latest.json.

Lee el reporte semanal más reciente (reports/<corte>/report.md) y la
adenda de timing más reciente (reports/<corte>/timing_summary.json),
que pueden tener cortes distintos. Solo transforma salidas del pipeline:
no calcula cifras nuevas salvo curvas acumuladas y remuestreo semanal
para graficar. Investigación educativa; no es asesoría financiera.

v2 fase 6: bloque aditivo `v2` (defaults, ambos universos con motores
cvxpy/robusto/mean-CVaR/NCO/regimen, validacion fase 5, ablacion
acumulativa fases 1-5) sin tocar las claves v1: un frontend viejo sigue
leyendo el JSON y este exportador tolera reportes v1 sin etf_clean ni
validation.json (bloques v2 vacios/None).
"""
from __future__ import annotations

import json
import math
import sys
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "frontend" / "data" / "latest.json"
sys.path.insert(0, str(ROOT))


def clean(obj):
    """Convierte NaN/inf a None y redondea floats para un JSON compacto."""
    if isinstance(obj, dict):
        return {k: clean(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [clean(v) for v in obj]
    if isinstance(obj, float):
        if math.isnan(obj) or math.isinf(obj):
            return None
        return round(obj, 6)
    return obj


def records(df: pd.DataFrame, index_name: str | None = None) -> list[dict]:
    df = df.reset_index(names=index_name) if index_name else df.reset_index(drop=True)
    return clean(df.to_dict("records"))


def latest_dir(pattern: str) -> Path:
    hits = sorted((ROOT / "reports").glob(pattern))
    if not hits:
        raise FileNotFoundError(f"Sin resultados para reports/{pattern}")
    return hits[-1].parent


def export_assets(cfg, rep: Path, meta: dict) -> None:
    """frontend/data/assets.json (fases C-G): fichas por activo.

    Lee paneles limpios data/clean + volumen de la caché cruda +
    weights.csv del corte; calcula con src/asset_level.py. Si falta
    algún insumo, escribe bloque vacío con nota (frontend degrada).
    Separado de latest.json para no inflarlo con series rolling."""
    out = ROOT / "frontend" / "data" / "assets.json"
    try:
        from src.asset_level import (asset_fichas, contraste_activos,
                                     load_volume_cache)
        from src.data import universe_tickers
        # rf histórico para el contraste: serie ^IRX/100 si existe
        rf_serie = None
        ctx_f = ROOT / "data" / "clean" / "context.csv"
        if ctx_f.exists():
            ctx = pd.read_csv(ctx_f, index_col=0, parse_dates=True)
            if "^IRX" in ctx and ctx["^IRX"].notna().any():
                rf_serie = (ctx["^IRX"] / 100).dropna()
        universos = {}
        for mode, sufijo, rep_dir, sleeve in (
                ("combined", "", rep, "combinado"),
                ("etf_clean", "_etf_clean", rep / "etf_clean",
                 "etf_clean")):
            precios_f = ROOT / "data" / "clean" / f"adjclose{sufijo}.csv"
            cierres_f = ROOT / "data" / "clean" / f"close{sufijo}.csv"
            pesos_f = rep_dir / "weights.csv"
            if not (precios_f.exists() and pesos_f.exists()):
                universos[mode] = None
                continue
            prices = pd.read_csv(precios_f, index_col=0, parse_dates=True)
            closes = pd.read_csv(cierres_f, index_col=0, parse_dates=True) \
                if cierres_f.exists() else prices
            weights = pd.read_csv(pesos_f, index_col=0)
            tickers = [t for t in universe_tickers(cfg, mode)
                       if t in prices.columns and t in weights.index]
            volume = load_volume_cache(tickers, ROOT)
            meta_u = {}
            if (rep_dir / "run_meta.json").exists():
                meta_u = json.loads(
                    (rep_dir / "run_meta.json").read_text())
            rf_u = float(meta_u.get("rf", meta.get("rf", 0.04)))
            bloque = asset_fichas(
                prices[tickers], closes.reindex(columns=tickers),
                volume, weights.loc[tickers], cfg, rf_u,
                mode, str(meta_u.get("as_of", meta.get("as_of"))))
            # Contraste buy&hold por activo vs moderado/1N/SPY sobre
            # la ventana OOS del walk-forward (aditivo; degrada a
            # None si falta oos_daily_returns.csv o el backtest).
            bloque["contraste"] = None
            oos_f = rep_dir / "oos_daily_returns.csv"
            bt_f = rep_dir / f"backtest_{sleeve}_rolling.csv"
            if oos_f.exists():
                try:
                    oos_idx = pd.read_csv(
                        oos_f, index_col=0, parse_dates=True).index
                    referencias = {}
                    if bt_f.exists():
                        bt = pd.read_csv(bt_f, index_col=0)
                        for clave, estrategia, etiqueta in (
                                ("moderado", "perfil_moderado",
                                 "Perfil moderado (modelo)"),
                                ("equal_weight", "equal_weight",
                                 "1/N (equal weight)"),
                                ("spy", "SPY_buy_hold",
                                 "SPY buy&hold")):
                            if estrategia not in bt.index:
                                continue
                            fila = bt.loc[estrategia]
                            referencias[clave] = {
                                "etiqueta": etiqueta,
                                "estrategia": estrategia,
                                **{c: (float(fila[c])
                                       if c in fila
                                       and pd.notna(fila[c]) else None)
                                   for c in ("sharpe", "cagr", "vol",
                                             "max_drawdown", "sortino",
                                             "calmar", "ret_acumulado",
                                             "turnover_anual")},
                            }
                            if clave == "spy" and referencias[clave][
                                    "turnover_anual"] is None:
                                referencias[clave]["turnover_anual"] = 0.0
                    bloque["contraste"] = contraste_activos(
                        prices[tickers], oos_idx,
                        rf_serie if rf_serie is not None else rf_u,
                        fichas=bloque.get("activos"),
                        referencias=referencias, universo=mode)
                except Exception as e:  # noqa: BLE001 - degradar bloque
                    print(f"WARN contraste {mode} degradado: {e}")
                    bloque["contraste"] = None
            universos[mode] = bloque
        # Régimen de mercado (contexto, no por activo) desde timing
        regimen = None
        tim_f = rep / "timing_score_history.csv"
        if tim_f.exists():
            hist = pd.read_csv(tim_f, index_col=0)
            regimen = {
                "fechas": [str(d)[:10] for d in hist.index],
                "p_calma": [float(v) for v in hist["p_calma"]],
                "p_transicion": [float(v) for v in hist["p_transicion"]],
                "p_estres": [float(v) for v in hist["p_estres"]],
                "spy": [float(v) for v in hist["spy"]],
                "nota": "probabilidades filtradas HMM de mercado; "
                        "contexto en la ficha, no régimen del activo",
            }
        data = {
            "meta": {
                "as_of": meta.get("as_of"),
                "generated_at_utc": datetime.now(timezone.utc).isoformat(),
                "fuente": "Yahoo Finance adjclose + volumen caché; "
                          "sin segunda fuente",
                "contrato_variable": "ticker, fecha, universo, ventana, "
                    "modelo, valor, unidad, disponibilidad, fuente, "
                    "params (diccionario en meta.unidades)",
                "unidades": {
                    "retornos_mu_vol": "fracción anual salvo sufijo _1d",
                    "var_cvar_1d": "fracción de pérdida diaria positiva",
                    "pesos_contrib": "fracción (1 = 100%)",
                    "adv": "acciones/día y USD/día al precio de corte",
                },
                "no_disponible": ["market_cap", "industria",
                                  "factores_fama_french_formales",
                                  "posterior_bayesiano",
                                  "regimen_por_activo"],
            },
            "universos": universos,
            "regimen_mercado": regimen,
        }
    except Exception as e:  # noqa: BLE001 - degradar, no romper latest
        data = {"meta": {"as_of": meta.get("as_of"),
                         "error": f"assets no generado: {e}"},
                "universos": {}, "regimen_mercado": None}
        print(f"WARN assets.json degradado: {e}")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(clean(data), ensure_ascii=False,
                              separators=(",", ":")))
    print(f"OK {out} {out.stat().st_size/1024:.0f} KB")


def main() -> None:
    cfg = yaml.safe_load((ROOT / "config.yaml").read_text())
    # Fase 0 v3: registro de experimentos -> N honesto para DSR (aditivo;
    # si el registro falta, fallback al conteo legacy de config)
    try:
        from src.registry import load_registry, registry_summary
        _reg = registry_summary(load_registry(
            ROOT / "reports" / "experiment_registry.jsonl"))
        dsr_trials_honesto = _reg["n_ensayos"] or None
    except Exception:  # noqa: BLE001 - exportador tolerante
        _reg, dsr_trials_honesto = None, None
    dsr_trials_legacy = cfg.get("validation", {}).get("dsr_legacy_trials", 35)
    dsr_trials = dsr_trials_honesto or cfg.get("validation", {}).get("dsr_trials")
    rep = latest_dir("*/report.md")
    tim = latest_dir("*/timing_summary.json")
    meta = json.loads((rep / "run_meta.json").read_text())
    risk = json.loads((rep / "risk.json").read_text())
    timing = json.loads((tim / "timing_summary.json").read_text())

    weights = pd.read_csv(rep / "weights.csv", index_col=0)
    stats = pd.read_csv(rep / "portfolio_stats.csv", index_col=0)

    def portfolio_block(names: list[str], w_df=None, s_df=None) -> list[dict]:
        w_df = weights if w_df is None else w_df
        s_df = stats if s_df is None else s_df
        out = []
        for name in names:
            if name not in w_df.columns or name not in s_df.index:
                continue
            w = w_df[name].sort_values(ascending=False)
            out.append({
                "id": name,
                "ret_esperado_anual": float(s_df.loc[name, "ret_esperado_anual"]),
                "vol_anual": float(s_df.loc[name, "vol_anual"]),
                "sharpe_esperado": float(s_df.loc[name, "sharpe_esperado"]),
                "pesos": [
                    {"ticker": t, "peso": float(v)}
                    for t, v in w.items() if v > 0.0005
                ],
                "n_posiciones_1pct": int((w > 0.01).sum()),
            })
        return out

    # Curvas de capital fuera de muestra (acumulado, remuestreo semanal)
    oos = pd.read_csv(rep / "oos_daily_returns.csv", index_col=0, parse_dates=True)
    equity = (1 + oos).cumprod().resample("W-FRI").last().dropna(how="all")
    # La etiqueta W-FRI del último bin puede caer después del corte;
    # se recorta a la última fecha real de datos.
    equity.index = equity.index.where(equity.index <= oos.index.max(),
                                      oos.index.max())
    drawdown = equity / equity.cummax() - 1

    score_hist = pd.read_csv(tim / "timing_score_history.csv", index_col=0)
    # Subseñales de estrés: historia diaria es pesada; se exporta el último
    # valor y la serie mensual para graficar.
    stress = pd.read_csv(tim / "timing_stress_subsignals.csv",
                         index_col=0, parse_dates=True)
    stress_m = stress.resample("ME").last()

    # --- Bloque v2 (aditivo, fase 6) -------------------------------------
    MOTORES = ["perfil_moderado_cvxpy", "robusto_moderado", "mean_cvar",
               "nco", "perfil_moderado_regime",
               "perfil_moderado_voltarget",
               "perfil_moderado_regime_voltarget"]

    def _json_si_existe(path):
        return json.loads(path.read_text()) if path.exists() else None

    def _records_si_existe(path, index_name=None):
        if not path.exists():
            return []
        return records(pd.read_csv(path, index_col=0), index_name) \
            if index_name else records(pd.read_csv(path))

    # --- Extensiones aditivas para visualizacion D3 (rediseno frontend) ---
    # Solo transforman series YA calculadas en reports/<corte>/: remuestreo
    # semanal, agrupacion top-12+Otros e histogramas. Ninguna cifra nueva
    # de modelo; si un artefacto falta, la clave queda None/[] y el
    # frontend degrada esa grafica sin inventar datos.
    def _equity_oos(rep_dir: Path):
        f = rep_dir / "oos_daily_returns.csv"
        if not f.exists():
            return None
        oos_u = pd.read_csv(f, index_col=0, parse_dates=True)
        eq = (1 + oos_u).cumprod().resample("W-FRI").last().dropna(how="all")
        eq.index = eq.index.where(eq.index <= oos_u.index.max(),
                                  oos_u.index.max())
        dd = eq / eq.cummax() - 1
        return {
            "fechas": [d.strftime("%Y-%m-%d") for d in eq.index],
            "series": {c: [float(v) for v in eq[c]] for c in eq.columns},
            "drawdown": {c: [float(v) for v in dd[c]] for c in dd.columns},
        }

    def _pesos_oos(rep_dir: Path, top_n: int = 12):
        carpeta = rep_dir / "weights_oos"
        if not carpeta.is_dir():
            return None
        out = {}
        for f in sorted(carpeta.glob("*.csv")):
            w = pd.read_csv(f, index_col=0)
            if w.empty:
                continue
            top = list(w.mean().sort_values(ascending=False).head(top_n).index)
            resto = [c for c in w.columns if c not in top]
            series = {c: [float(v) for v in w[c]] for c in top}
            if resto:
                series["Otros"] = [float(v) for v in w[resto].sum(axis=1)]
            out[f.stem] = {
                "fechas": [str(d)[:10] for d in w.index],
                "series": series,
            }
        return out or None

    def _ranking_ic_serie(rep_dir: Path):
        f = rep_dir / "ranking_ic.csv"
        if not f.exists():
            return None
        ic = pd.read_csv(f)
        return {
            "fechas": [str(d)[:10] for d in ic["fecha"]],
            "ic": [float(v) for v in ic["ic_spearman"]],
            "n_activos": [float(v) for v in ic["n_activos"]]
            if "n_activos" in ic else [],
        }

    def _retornos_oos_moderado(rep_dir: Path, bins: int = 60):
        """Histograma de retornos diarios OOS del perfil moderado.

        Poblacion OOS (walk-forward); las lineas VaR/EVT del bloque
        `riesgo` son de la ventana de estimacion: el frontend rotula
        ambas poblaciones, no se mezclan en silencio.
        """
        f = rep_dir / "oos_daily_returns.csv"
        if not f.exists():
            return None
        oos_u = pd.read_csv(f, index_col=0, parse_dates=True)
        if "perfil_moderado" not in oos_u.columns:
            return None
        r = oos_u["perfil_moderado"].dropna()
        if r.empty:
            return None
        conteos, bordes = __import__("numpy").histogram(r, bins=bins)
        return {
            "n": int(len(r)),
            "desde": str(r.index.min().date()),
            "hasta": str(r.index.max().date()),
            "media_diaria": float(r.mean()),
            "sigma_diaria": float(r.std(ddof=1)),
            "bordes": [float(v) for v in bordes],
            "conteos": [int(v) for v in conteos],
        }

    def bloque_universo(rep_dir: Path, sleeve_rolling: str):
        if not (rep_dir / "weights.csv").exists():
            return None
        w_df = pd.read_csv(rep_dir / "weights.csv", index_col=0)
        s_df = pd.read_csv(rep_dir / "portfolio_stats.csv", index_col=0)
        meta_u = _json_si_existe(rep_dir / "run_meta.json") or {}
        return {
            "as_of": meta_u.get("as_of"),
            "fetched_at_utc": meta_u.get("fetched_at_utc"),
            "data_sources": meta_u.get("data_sources"),
            "cache_fallback_tickers": meta_u.get(
                "cache_fallback_tickers"),
            "perfiles": portfolio_block(
                ["perfil_conservador", "perfil_moderado",
                 "perfil_agresivo"], w_df, s_df),
            "optimizadores": portfolio_block(
                ["min_varianza", "max_sharpe", "risk_parity", "hrp",
                 "max_diversificacion", "equal_weight"], w_df, s_df),
            "motores": portfolio_block(MOTORES, w_df, s_df),
            "backtest_rolling": _records_si_existe(
                rep_dir / f"backtest_{sleeve_rolling}_rolling.csv",
                "estrategia"),
            "backtest_expanding": _records_si_existe(
                rep_dir / f"backtest_{sleeve_rolling}_expanding.csv",
                "estrategia"),
            "riesgo": _json_si_existe(rep_dir / "risk.json"),
            "montecarlo": _records_si_existe(rep_dir / "montecarlo.csv"),
            "validacion": _json_si_existe(rep_dir / "validation.json"),
            "factores": _records_si_existe(
                rep_dir / "factor_attribution.csv"),
            "regimen": meta_u.get("regime"),
            "ranking_ic": meta_u.get("ranking_ic"),
            # Aditivo D3: series ya calculadas, ver helpers arriba.
            "asignacion_moderado": _records_si_existe(
                rep_dir / "allocation_moderado.csv", "ticker"),
            "equity_oos": _equity_oos(rep_dir),
            "pesos_oos": _pesos_oos(rep_dir),
            "ranking_ic_serie": _ranking_ic_serie(rep_dir),
            "retornos_oos_moderado": _retornos_oos_moderado(rep_dir),
        }

    def _registro_entradas():
        f = ROOT / "reports" / "experiment_registry.jsonl"
        if not f.exists():
            return []
        out = []
        for linea in f.read_text().splitlines():
            if not linea.strip():
                continue
            try:
                e = json.loads(linea)
            except json.JSONDecodeError:
                continue
            out.append({k: e.get(k) for k in (
                "id", "fecha", "fuente", "origen", "etapa", "estrategia",
                "universo", "ventana", "estado", "semilla", "nota",
                "hiperparams", "metricas", "git_sha")})
        return out

    ablacion_filas = []
    # v1_baseline vive solo como tabla en ablation_v2.md (sin CSV):
    # se parsea de ahi, no se escriben cifras a mano en el exportador.
    abl_md = ROOT / "reports" / "ablation_v2.md"
    if abl_md.exists():
        for linea in abl_md.read_text().splitlines():
            if linea.startswith("| v1_baseline |"):
                c = [x.strip() for x in linea.strip("|").split("|")]
                def _pct(s):
                    return float(s.rstrip("%")) / 100 if s.endswith("%") \
                        else None
                ic = c[9].strip("[]").split(",") if c[9].startswith("[") \
                    else [None, None]
                ablacion_filas.append({
                    "etapa": c[0], "estrategia": c[1],
                    "sharpe": float(c[2]), "cagr": _pct(c[3]),
                    "vol": _pct(c[4]), "max_dd": _pct(c[5]),
                    "calmar": float(c[6]),
                    "turnover_anual": float(c[7]) if c[7] not in ("—", "")
                    else None,
                    "pos_gt_1pct_ultimo": float(c[8]) if c[8] else None,
                    "ic95_lo": float(ic[0]) if ic[0] else None,
                    "ic95_hi": float(ic[1]) if len(ic) > 1 and ic[1]
                    else None,
                })
    for fase in (1, 2, 3, 4, 5):
        f = ROOT / "reports" / f"ablation_phase{fase}.csv"
        if f.exists():
            ablacion_filas += records(pd.read_csv(f))
    v2 = {
        "defaults": {
            "universe_mode": cfg.get("universe_mode"),
            "weekly_universes": cfg.get("weekly_universes"),
            "mu_method": cfg.get("estimation", {}).get("mu_method"),
            "cov_method": cfg.get("estimation", {}).get("cov_method"),
            "optimizer_engine": cfg.get("optimizer", {}).get("engine"),
            "gamma_turnover": cfg.get("optimizer", {}).get("gamma_turnover"),
            "regime_enabled": cfg.get("regime", {}).get("enabled"),
            "vol_target_enabled": cfg.get("regime", {}).get(
                "vol_target_enabled"),
            "no_trade_tau": cfg.get("validation", {}).get("no_trade_tau"),
            "dsr_trials": dsr_trials,
            "dsr_trials_legacy": dsr_trials_legacy,
            "min_weight": cfg.get("constraints", {}).get("min_weight"),
            "hrp_min_weight_exempt": cfg.get("constraints", {}).get(
                "hrp_min_weight_exempt"),
        },
        "universos": {
            "combined": bloque_universo(rep, "combinado"),
            "etf_clean": bloque_universo(rep / "etf_clean", "etf_clean"),
        },
        "ablacion": {
            "filas": ablacion_filas,
            "resumen_fase5": _json_si_existe(
                ROOT / "reports" / "ablation_phase5_resumen.json"),
        },
        # Aditivo D3: mapas de config para exposicion sector/clase.
        "mapa_sectores": cfg.get("sectors") or {},
        "mapa_clases": {
            ticker: clase
            for clase, tickers in (cfg.get("asset_classes") or {}).items()
            for ticker in tickers
        },
        # Aditivo Fase 0 v3: registro/definiciones corregidas.
        "registro": _reg,
        # Aditivo fases C-G: entradas del registro navegables (09) y
        # esquema humano (08). El pipeline nunca lee notas humanas.
        "registro_entradas": _registro_entradas(),
        "human": {
            "schema_version": (cfg.get("human", {}) or {}).get(
                "schema_version", 1),
            "repo_notes_path": (cfg.get("human", {}) or {}).get(
                "repo_notes_path", "human/notes.json"),
            "dimensiones_cualitativas": (cfg.get("human", {}) or {}).get(
                "qualitative_dimensions", []),
            "almacenamiento": "localStorage + export/import JSON + "
                              "commit opcional a human/notes.json; "
                              "sin credenciales en frontend",
            "efecto_en_pesos": "ninguno en v1: informativo, separado "
                               "de las estimaciones cuantitativas",
        },
        "definiciones": {
            "turnover": "una vía: media mensual de (1/2)Σ|Δw| × 12 "
                        "(valores históricos sin cambio; antes la ablación "
                        "los declaraba Σ|Δw|, que sería el doble)",
            "dsr": "N y V del registro de experimentos "
                   "(configuraciones distintas OOS, cota inferior); "
                   "dsr_legacy reproduce el N=35 anterior",
            "montecarlo_vol": "los 4 métodos comparten mu y vol del "
                              "portafolio (modelo); ver base_vol por fila "
                              "e IC95 de Monte Carlo",
        },
        "topes": {
            "sector_cap": cfg.get("constraints", {}).get("sector_cap"),
            "asset_class_caps": cfg.get("constraints", {}).get(
                "asset_class_caps"),
        },
    }


    data = {
        "meta": {
            "as_of": meta["as_of"],
            "timing_as_of": timing["as_of"],
            "generated_at_utc": datetime.now(timezone.utc).isoformat(),
            "capital_usd_ilustrativo": cfg["capital_usd"],
            "seed": meta["seed"],
            "rf": meta["rf"],
            "rf_label": meta["rf_label"],
            "config_sha256": meta["config_sha256"],
            "mc_df_t": meta.get("mc_df_t"),
            "etfs": cfg["etfs"],
            "stocks": cfg["stocks"],
            "benchmarks": cfg["benchmarks"],
            "costos_bps": cfg["transaction_cost_bps"] + cfg["slippage_bps"],
            "fuente_datos": "Yahoo Finance (adjclose), sin segunda fuente",
            "universe_mode": meta.get("universe_mode"),
            "weekly_universes": cfg.get("weekly_universes"),
            "no_trade_tau": cfg.get("validation", {}).get("no_trade_tau"),
            "dsr_trials": dsr_trials,
            "dsr_trials_legacy": dsr_trials_legacy,
            "turnover_definicion": "una vía: media mensual de (1/2)Σ|Δw| × 12",
            "fetched_at_utc": meta.get("fetched_at_utc"),
            "data_sources": meta.get("data_sources"),
            "cache_fallback_tickers": meta.get(
                "cache_fallback_tickers"),
        },
        "perfiles": portfolio_block(
            ["perfil_conservador", "perfil_moderado", "perfil_agresivo"]),
        "optimizadores": portfolio_block(
            ["min_varianza", "max_sharpe", "risk_parity", "hrp",
             "max_diversificacion", "equal_weight"]),
        "asignacion_moderado": records(
            pd.read_csv(rep / "allocation_moderado.csv", index_col=0), "ticker"),
        "riesgo": {
            **risk,
            "estres": records(pd.read_csv(rep / "stress.csv", index_col=0), "escenario"),
        },
        "montecarlo": records(pd.read_csv(rep / "montecarlo.csv")),
        "backtest": {
            **{name: records(
                pd.read_csv(rep / f"backtest_{name}.csv", index_col=0),
                "estrategia")
               for name in ["combinado_rolling", "combinado_expanding",
                            "solo_etfs_rolling", "solo_acciones_rolling"]
               if (rep / f"backtest_{name}.csv").exists()},
            **({"etf_clean_rolling": records(
                pd.read_csv(rep / "etf_clean" / "backtest_etf_clean_rolling.csv",
                            index_col=0), "estrategia")}
               if (rep / "etf_clean" / "backtest_etf_clean_rolling.csv").exists()
               else {}),
        },
        "equity_oos": {
            "fechas": [d.strftime("%Y-%m-%d") for d in equity.index],
            "series": {c: [float(v) for v in equity[c]] for c in equity.columns},
            "drawdown": {c: [float(v) for v in drawdown[c]] for c in drawdown.columns},
        },
        "ranking": records(pd.read_csv(rep / "ranking.csv", index_col=0), "ticker"),
        "eda": records(pd.read_csv(rep / "eda.csv", index_col=0), "ticker"),
        "covarianza": records(
            pd.read_csv(rep / "covariance_diagnostics.csv", index_col=0), "estimador"),
        "timing": {
            "resumen": timing,
            "validacion": records(pd.read_csv(tim / "timing_validation.csv")),
            "estacionalidad": records(pd.read_csv(tim / "timing_seasonality.csv")),
            "scores_activos": records(pd.read_csv(tim / "timing_asset_scores.csv")),
            "subsenales_estres": {
                "ultimo": clean(stress.iloc[-1].to_dict()),
                "ultima_fecha": str(stress.index[-1].date()),
                "mensual": {
                    "fechas": [d.strftime("%Y-%m-%d") for d in stress_m.index],
                    "series": {
                        c: [None if pd.isna(v) else float(v) for v in stress_m[c]]
                        for c in stress_m.columns
                    },
                },
            },
            "historia": {
                "fechas": [str(d)[:10] for d in score_hist.index],
                "score": [float(v) for v in score_hist["score"]],
                "p_calma": [float(v) for v in score_hist["p_calma"]],
                "p_transicion": [float(v) for v in score_hist["p_transicion"]],
                "p_estres": [float(v) for v in score_hist["p_estres"]],
                "spy": [float(v) for v in score_hist["spy"]],
            },
        },
        "v2": v2,
    }

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(clean(data), ensure_ascii=False, separators=(",", ":")))
    print(f"OK {OUT} corte={meta['as_of']} timing={timing['as_of']} "
          f"{OUT.stat().st_size/1024:.0f} KB")
    export_assets(cfg, rep, meta)


if __name__ == "__main__":
    main()
