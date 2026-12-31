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




def test_rf_sin_lookahead():
    """Cambiar rf/retornos futuros no altera pesos pasados (tarea 2)."""
    from src.backtest import walk_forward, _rf_at
    rng = np.random.default_rng(2)
    idx = pd.bdate_range("2018-01-01", periods=1100)
    tickers = [f"T{i}" for i in range(5)]
    rets = pd.DataFrame(rng.normal(0.0004, 0.01, (1100, 5)),
                        index=idx, columns=tickers)
    rf = pd.Series(0.02, index=idx)
    cfg = _cfg_sintetico(tickers)
    bt1 = walk_forward(rets, tickers, cfg, rf, "rolling")
    corte = idx[900]
    rets2, rf2 = rets.copy(), rf.copy()
    rets2.iloc[901:] = rng.normal(0.05, 0.10, rets2.iloc[901:].shape)
    rf2.iloc[901:] = 0.50
    bt2 = walk_forward(rets2, tickers, cfg, rf2, "rolling")
    for s in bt1["weights"]:
        for w1, w2 in zip(bt1["weights"][s], bt2["weights"][s]):
            if w1.name <= corte:
                assert np.allclose(w1.values, w2.values), \
                    f"pesos pasados de {s} cambiaron con datos futuros"
    # _rf_at usa estrictamente el pasado
    rf3 = pd.Series([0.01, 0.02, 0.03], index=pd.to_datetime(
        ["2020-01-01", "2020-01-02", "2020-01-03"]))
    assert _rf_at(rf3, pd.Timestamp("2020-01-03"), 0.04) == 0.02



def test_costos_deriva_y_nocional():
    """Costo = sum|w_obj − w_derivado| × 10 bps; pesos derivan (tarea 4).

    Con retornos cero tras el primer rebalanceo, el segundo rebalanceo de
    equal_weight no opera nada (sin deriva que corregir) y el costo inicial
    es 1.0 × 10 bps (compra completa), no 0.5 × 10 bps como antes."""
    from src.backtest import walk_forward
    idx = pd.bdate_range("2018-01-01", periods=900)
    tickers = [f"T{i}" for i in range(5)]
    comun = 0.001 * np.sin(np.arange(900) / 7.0)  # mismo retorno: sin deriva relativa
    rets = pd.DataFrame(np.repeat(comun[:, None], 5, axis=1),
                        index=idx, columns=tickers)
    cfg = _cfg_sintetico(tickers)
    bt = walk_forward(rets, tickers, cfg, 0.0, "rolling")
    ew = bt["daily"]["equal_weight"]
    offset = 900 - len(ew)
    assert abs(ew.iloc[0] - comun[offset] - (-(5 + 5) / 1e4)) < 1e-12, ew.iloc[0]
    assert np.allclose(ew.iloc[1:].values, comun[offset + 1:])
    assert bt["turnover"]["equal_weight"][0] == 0.5
    assert all(abs(t) < 1e-12 for t in bt["turnover"]["equal_weight"][1:])



def test_bootstrap_recentrado():
    """El bootstrap usa el mismo mu que normal/t, también para SPY (tarea 6)."""
    from src.montecarlo import _recenter, simulate
    rng = np.random.default_rng(3)
    hist = rng.normal(0.001, 0.01, (500, 2))  # media histórica alta
    mu_d = np.array([0.10 / 252, 0.08 / 252])
    adj = _recenter(hist, mu_d)
    assert np.allclose(adj.mean(axis=0), mu_d, atol=1e-12)
    assert np.allclose(adj.std(axis=0), hist.std(axis=0), atol=1e-9)
    idx = pd.bdate_range("2020-01-01", periods=500)
    cfg = dict(CFG, mc_paths=4000)
    mc = simulate(pd.Series(hist[:, 0], index=idx),
                  pd.Series(hist[:, 1], index=idx),
                  0.10, 0.16, cfg, spy_mu_ann=0.08)
    m12 = mc[mc.horizonte == "12_meses"].set_index("metodo")
    # medianas de los tres métodos en el mismo vecindario (antes el
    # bootstrap heredaba ~28% anual de la historia sintética)
    assert abs(m12.loc["block_bootstrap", "p50"]
               - m12.loc["normal", "p50"]) < 0.08



def test_ic_sharpe_pareado():
    """IC95 de Sharpe vs 1/N: serie idéntica a la base -> IC [0,0] (tarea 7)."""
    from src.backtest import sharpe_diff_ci
    rng = np.random.default_rng(4)
    idx = pd.bdate_range("2018-01-01", periods=800)
    base = pd.Series(rng.normal(0.0005, 0.01, 800), index=idx)
    daily = {"equal_weight": base, "copia": base.copy(),
             "ruido": pd.Series(rng.normal(0, 0.01, 800), index=idx)}
    ci = sharpe_diff_ci(daily, 0.02, CFG, n_boot=500)
    assert abs(ci.loc["copia", "sharpe_diff_vs_ew"]) < 1e-12
    assert abs(ci.loc["copia", "ic95_lo"]) < 1e-12
    assert abs(ci.loc["copia", "ic95_hi"]) < 1e-12
    assert ci.loc["ruido", "ic95_lo"] < ci.loc["ruido", "sharpe_diff_vs_ew"] \
        < ci.loc["ruido", "ic95_hi"]



def test_hrp_topes_sectoriales():
    """HRP respeta tope sectorial y por activo (tarea 8)."""
    from src.optimize import hrp
    # 6 acciones de un sector casi sin riesgo + 6 ETFs volátiles:
    # HRP crudo concentraría en el sector; el tope es 40%.
    tickers = [f"S{i}" for i in range(6)] + list(CFG["etfs"][:6])
    vols = np.array([0.02] * 6 + [0.30] * 6)
    S = np.diag(vols ** 2)
    mu = pd.Series(np.zeros(12), index=tickers)
    cov = pd.DataFrame(S, index=tickers, columns=tickers)
    cfg = dict(CFG, sectors={f"S{i}": "SectorX" for i in range(6)})
    w = hrp(mu, cov, tickers, cfg)
    assert abs(w.sum() - 1) < 1e-8 and (w >= 0).all()
    assert w[:6].sum() <= CFG["constraints"]["sector_cap_stocks"] + 1e-6, w[:6].sum()
    assert (w[:6] <= CFG["constraints"]["max_weight_stock"] + 1e-9).all()
    assert (w[6:] <= CFG["constraints"]["max_weight_etf"] + 1e-9).all()



def test_mu_capm_opcion():
    """CAPM: ancla rf+beta*prima con beta de entrenamiento; default ancla."""
    from src.covariance import expected_returns
    rng = np.random.default_rng(5)
    idx = pd.bdate_range("2020-01-01", periods=600)
    spy = pd.Series(rng.normal(0.0004, 0.01, 600), index=idx)
    rets = pd.DataFrame({"SPY": spy, "X2": 2 * spy + rng.normal(0, 0.002, 600),
                         "X0": rng.normal(0, 0.005, 600)}, index=idx)
    cfg = dict(CFG)
    mu_ancla = expected_returns(rets, cfg, 0.04, spy)
    cfg_capm = dict(CFG, expected_return=dict(CFG["expected_return"],
                                              method="capm"))
    mu_capm = expected_returns(rets, cfg_capm, 0.04, spy)
    # beta X2≈2 -> ancla 0.04+2*0.05=14% > ancla fija 8%: mu mayor
    assert mu_capm["X2"] > mu_ancla["X2"]
    # beta X0≈0 -> ancla ≈ rf 4% < 8%: mu menor
    assert mu_capm["X0"] < mu_ancla["X0"]
    assert CFG["expected_return"]["method"] == "ancla"  # desactivado

if __name__ == "__main__":
    test_risk_parity_contribuciones_iguales()
    test_solve_falla_en_voz_alta()
    test_rf_sin_lookahead()
    test_costos_deriva_y_nocional()
    test_bootstrap_recentrado()
    test_ic_sharpe_pareado()
    test_hrp_topes_sectoriales()
    test_mu_capm_opcion()
    print("UNIT OK (tareas 1-8)")
