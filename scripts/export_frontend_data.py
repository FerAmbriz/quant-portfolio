#!/usr/bin/env python3
"""Exporta las salidas del pipeline a frontend/data/latest.json.

Lee el reporte semanal más reciente (reports/<corte>/report.md) y la
adenda de timing más reciente (reports/<corte>/timing_summary.json),
que pueden tener cortes distintos. Solo transforma salidas del pipeline:
no calcula cifras nuevas salvo curvas acumuladas y remuestreo semanal
para graficar. Investigación educativa; no es asesoría financiera.
"""
from __future__ import annotations

import json
import math
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "frontend" / "data" / "latest.json"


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


def main() -> None:
    cfg = yaml.safe_load((ROOT / "config.yaml").read_text())
    rep = latest_dir("*/report.md")
    tim = latest_dir("*/timing_summary.json")
    meta = json.loads((rep / "run_meta.json").read_text())
    risk = json.loads((rep / "risk.json").read_text())
    timing = json.loads((tim / "timing_summary.json").read_text())

    weights = pd.read_csv(rep / "weights.csv", index_col=0)
    stats = pd.read_csv(rep / "portfolio_stats.csv", index_col=0)

    def portfolio_block(names: list[str]) -> list[dict]:
        out = []
        for name in names:
            w = weights[name].sort_values(ascending=False)
            out.append({
                "id": name,
                "ret_esperado_anual": float(stats.loc[name, "ret_esperado_anual"]),
                "vol_anual": float(stats.loc[name, "vol_anual"]),
                "sharpe_esperado": float(stats.loc[name, "sharpe_esperado"]),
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
            name: records(pd.read_csv(rep / f"backtest_{name}.csv", index_col=0),
                          "estrategia")
            for name in ["combinado_rolling", "combinado_expanding",
                         "solo_etfs_rolling", "solo_acciones_rolling"]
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
    }

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(clean(data), ensure_ascii=False, separators=(",", ":")))
    print(f"OK {OUT} corte={meta['as_of']} timing={timing['as_of']} "
          f"{OUT.stat().st_size/1024:.0f} KB")


if __name__ == "__main__":
    main()
