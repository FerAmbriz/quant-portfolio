#!/usr/bin/env python3
"""Verificaciones de cordura sobre la corrida más reciente."""
import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
rep = sorted((ROOT / "reports").glob("*/report.md"))[-1].parent
w = pd.read_csv(rep / "weights.csv", index_col=0)
assert (w.sum().sub(1).abs() < 1e-6).all(), "pesos no suman 1"
assert (w >= -1e-9).all().all(), "pesos negativos"
mc = pd.read_csv(rep / "montecarlo.csv")
assert (mc.p5 <= mc.p50).all() and (mc.p50 <= mc.p95).all(), "percentiles MC desordenados"
assert mc.prob_perdida.between(0, 1).all()
for f in rep.glob("backtest_*.csv"):
    bt = pd.read_csv(f, index_col=0)
    assert bt[["cagr", "vol", "sharpe"]].notna().all().all(), f"NaNs en {f.name}"
risk = json.load(open(rep / "risk.json"))
assert risk["cvar99_hist_1d"] >= risk["var99_hist_1d"] > 0
# --- v2 fase 5/6: artefactos nuevos si la corrida ya los genera ---
# (tolerante con reportes v1 previos; tras la corrida v2 son obligatorios
# en la practica porque run_weekly siempre los escribe)
if (rep / "validation.json").exists():
    val = json.load(open(rep / "validation.json"))
    for clave in ("dsr", "stationary_vs_ew", "breakeven_vs_ew",
                  "var_backtest_oos_moderado", "ranking_ic",
                  "factores_por_perfil", "pesos_oos_resumen"):
        assert clave in val, f"validation.json sin {clave}"
    assert "fhs_garch" in set(mc.metodo), "Monte Carlo sin metodo FHS"
    assert risk["evt_pot_ventana"]["cvar99_evt_1d"] >= \
        risk["evt_pot_ventana"]["var99_evt_1d"]
    wo = sorted((rep / "weights_oos").glob("*.csv"))
    assert wo, "sin series de pesos OOS por estrategia"
    for f in wo:
        wdf = pd.read_csv(f, index_col=0)
        assert (wdf.sum(axis=1).sub(1).abs() < 1e-6).all(), f"pesos OOS {f.name}"
    fa = pd.read_csv(rep / "factor_attribution.csv")
    for _perfil, g in fa.groupby("perfil"):
        assert abs(g.share_varianza.sum() - 1) < 1e-6, "shares factores != 1"
    # etf_clean (fase 6): mismos artefactos v2 en el segundo universo
    rep_e = rep / "etf_clean"
    if (rep_e / "validation.json").exists():
        val_e = json.load(open(rep_e / "validation.json"))
        for clave in ("dsr", "stationary_vs_ew", "breakeven_vs_ew",
                      "var_backtest_oos_moderado", "ranking_ic",
                      "factores_por_perfil", "pesos_oos_resumen"):
            assert clave in val_e, f"etf_clean validation.json sin {clave}"
        w_e = pd.read_csv(rep_e / "weights.csv", index_col=0)
        assert (w_e.sum().sub(1).abs() < 1e-6).all(), "etf_clean pesos"
        assert (w_e >= -1e-9).all().all(), "etf_clean pesos negativos"
        mc_e = pd.read_csv(rep_e / "montecarlo.csv")
        assert "fhs_garch" in set(mc_e.metodo), "etf_clean MC sin FHS"
        for f in sorted((rep_e / "weights_oos").glob("*.csv")):
            wdf = pd.read_csv(f, index_col=0)
            assert (wdf.sum(axis=1).sub(1).abs() < 1e-6).all(), \
                f"etf_clean pesos OOS {f.name}"
    import runpy as _runpy
    import sys as _sys
    for _dir in [rep] + ([rep_e] if (rep_e / "weights.csv").exists()
                         else []):
        _argv = _sys.argv
        _sys.argv = ["check_weights.py", str(_dir)]
        try:
            _runpy.run_path(str(ROOT / "scripts" / "check_weights.py"),
                            run_name="__main__")
        except SystemExit as e:
            assert e.code in (0, None), f"check_weights fallo: {e.code}"
        finally:
            _sys.argv = _argv
    print(f"SMOKE V2 OK — {rep.name}: validation/DSR/FHS/EVT/factores/"
          "pesos OOS/check_weights (ambos universos)")
print(f"SMOKE OK — {rep.name}: pesos suman 1, MC ordenado, backtests sin NaN, CVaR>=VaR")

# Tests unitarios sintéticos de las correcciones (sin red ni datos)
import runpy
runpy.run_path(str(ROOT / "tests" / "unit_correcciones.py"), run_name="__main__")
runpy.run_path(str(ROOT / "tests" / "unit_v2.py"), run_name="__main__")
runpy.run_path(str(ROOT / "tests" / "unit_fase0.py"), run_name="__main__")
runpy.run_path(str(ROOT / "tests" / "unit_validacion.py"), run_name="__main__")
runpy.run_path(str(ROOT / "tests" / "unit_asset_level.py"), run_name="__main__")
