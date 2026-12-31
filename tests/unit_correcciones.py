#!/usr/bin/env python3
"""Tests unitarios de las correcciones (sintéticos, sin datos ni red).

Se ejecutan desde tests/smoke.py para que CI los corra en cada PR.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
CFG = yaml.safe_load((ROOT / "config.yaml").read_text())


def _cfg_sintetico(tickers):
    cfg = dict(CFG)
    cfg["etfs"] = tickers          # tope ETF 35%: no activo con n>=8
    cfg["sectors"] = {}
    return cfg


def test_risk_parity_contribuciones_iguales():
    from src.optimize import risk_parity
    rng = np.random.default_rng(0)
    n = 8
    A = rng.normal(size=(n, n))
    S = A @ A.T / n * 0.04 + np.eye(n) * 0.01
    tickers = [f"T{i}" for i in range(n)]
    mu = pd.Series(np.zeros(n), index=tickers)
    cov = pd.DataFrame(S, index=tickers, columns=tickers)
    w = risk_parity(mu, cov, tickers, _cfg_sintetico(tickers))
    assert abs(w.sum() - 1) < 1e-8 and (w >= 0).all()
    assert (w < CFG["constraints"]["max_weight_etf"] - 1e-6).all(), "tope activo"
    rc = w * (S @ w)
    rcn = rc / rc.sum()
    assert np.allclose(rcn, 1 / n, atol=2e-3), f"rc normalizadas desiguales: {rcn}"


def test_solve_falla_en_voz_alta():
    from src.optimize import _solve
    tickers = [f"T{i}" for i in range(4)]
    # objetivo imposible de minimizar con gradiente NaN -> debe lanzar
    try:
        _solve(lambda w: np.nan, lambda w: np.full_like(w, np.nan),
               4, tickers, _cfg_sintetico(tickers))
    except RuntimeError:
        return
    raise AssertionError("_solve no lanzó ante no convergencia")


if __name__ == "__main__":
    test_risk_parity_contribuciones_iguales()
    test_solve_falla_en_voz_alta()
    print("UNIT OK (tarea 1: risk parity + _solve)")
