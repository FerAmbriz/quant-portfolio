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
print(f"SMOKE OK — {rep.name}: pesos suman 1, MC ordenado, backtests sin NaN, CVaR>=VaR")

# Tests unitarios sintéticos de las correcciones (sin red ni datos)
import runpy
runpy.run_path(str(ROOT / "tests" / "unit_correcciones.py"), run_name="__main__")
runpy.run_path(str(ROOT / "tests" / "unit_v2.py"), run_name="__main__")
