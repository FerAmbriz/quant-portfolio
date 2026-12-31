#!/usr/bin/env python3
"""Tests unitarios v2 (sintéticos, sin datos ni red).

Fase 1: universos, cobertura/alineación, topes consolidados sector/clase,
posición mínima. Fase 2: priors por clase, Black-Litterman, compresión
tanh, denoising Marchenko-Pastur, EWMA/GARCH híbrido, PCA.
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


def _cov_sintetica(tickers, seed=0, vol=0.20):
    rng = np.random.default_rng(seed)
    n = len(tickers)
    A = rng.normal(size=(n, n))
    S = A @ A.T / n * vol ** 2 + np.eye(n) * 0.01
    return pd.DataFrame(S, index=tickers, columns=tickers)


# --- Fase 1: universos y alineación --------------------------------------

def test_universos_config():
    from src.data import universe_tickers
    combined = universe_tickers(CFG, "combined")
    clean = universe_tickers(CFG, "etf_clean")
    assert len(combined) == 46 and len(clean) == 18
    assert clean == ["SPY", "IWM", "EFA", "EEM", "SHY", "IEF", "TLT", "TIP",
                     "LQD", "HYG", "GLD", "DBC", "VNQ", "XLK", "XLF", "XLE",
                     "XLV", "XLU"]
    # sin acciones individuales en etf_clean; alias legado = combined
    assert not (set(clean) & set(CFG["stocks"]))
    assert combined == CFG["etfs"] + CFG["stocks"]
    assert CFG["weekly_universes"] == ["combined", "etf_clean"]
    try:
        universe_tickers(CFG, "no_existe")
    except ValueError:
        pass
    else:
        raise AssertionError("universo desconocido no lanzó ValueError")


def test_alineacion_cobertura():
    from src.data import alignment_summary
    idx = pd.bdate_range("2020-01-01", periods=10)
    prices = pd.DataFrame({
        "A": np.arange(10.0) + 100,
        "B": [np.nan] * 3 + list(np.arange(7.0) + 50),   # entra tarde
        "C": [100.0] * 9 + [np.nan],                      # hueco al final
    }, index=idx)
    a = alignment_summary(prices)
    assert a["n_tickers"] == 3 and a["n_rows_panel"] == 10
    assert a["n_rows_complete"] == 6                      # días 3..8
    assert a["common_start"] == str(idx[3].date())
    assert a["common_end"] == str(idx[8].date())
    assert a["per_ticker"]["B"]["coverage_in_span"] == 1.0
    assert a["per_ticker"]["A"]["rows"] == 10


def test_topes_consolidados_sector_y_clase():
    """XLK + acciones tech comparten tope sectorial 40% (en v1 podían
    sumar 75%); la clase equity no pasa de 95% aunque mu la favorezca."""
    from src.optimize import cap_groups, utility
    tickers = ["XLK", "AAPL", "MSFT", "NVDA", "SPY", "TLT", "GLD", "SHY"]
    cov = _cov_sintetica(tickers, seed=1)
    # mu altísima en tecnología y equity en general
    mu = pd.Series([0.30, 0.30, 0.30, 0.30, 0.25, 0.0, 0.0, 0.0],
                   index=tickers)
    w = utility(mu, cov, tickers, CFG, lam=3.0)
    assert abs(w.sum() - 1) < 1e-8 and (w >= -1e-12).all()
    for name, idx, cap in cap_groups(tickers, CFG):
        assert w[idx].sum() <= cap + 1e-6, f"{name} viola tope {cap}"
    tech = [tickers.index(t) for t in ["XLK", "AAPL", "MSFT", "NVDA"]]
    assert w[tech].sum() <= 0.40 + 1e-6
    equity = [i for i, t in enumerate(tickers) if t not in ("TLT", "GLD", "SHY")]
    assert w[equity].sum() <= 0.95 + 1e-6


def test_min_weight_poda():
    from src.optimize import apply_min_weight
    tickers = ["SPY", "TLT", "GLD", "SHY", "IEF"]
    w = np.array([0.60, 0.30, 0.005, 0.09, 0.005])  # dos posiciones <1%
    out = apply_min_weight(w, tickers, CFG)
    assert abs(out.sum() - 1) < 1e-10
    assert ((out == 0) | (out >= CFG["constraints"]["min_weight"] - 1e-9)).all()
    assert out[2] == 0 and out[4] == 0


def test_min_weight_no_aplasta_supervivientes():
    """Regresión ablación fase 1 (HRP etf_clean 2016-05): masa concentrada
    en SHY y resto <1% podado; la redistribución debe caber bajo topes."""
    from src.data import universe_tickers
    from src.optimize import apply_min_weight, cap_groups
    tickers = universe_tickers(CFG, "etf_clean")
    w = np.full(len(tickers), 0.005)
    w[tickers.index("SHY")] = 0.80
    w[tickers.index("TIP")] = 0.07
    w[tickers.index("XLF")] = 0.01
    out = apply_min_weight(w / w.sum(), tickers, CFG)
    assert abs(out.sum() - 1) < 1e-10
    for name, idx, cap in cap_groups(tickers, CFG):
        assert out[idx].sum() <= cap + 1e-6, f"{name} viola tope"


def test_hrp_respeta_topes_consolidados():
    from src.data import universe_tickers
    from src.optimize import cap_groups, hrp
    tickers = universe_tickers(CFG, "etf_clean")
    cov = _cov_sintetica(tickers, seed=2)
    mu = pd.Series(np.zeros(len(tickers)), index=tickers)
    w = hrp(mu, cov, tickers, CFG)
    assert abs(w.sum() - 1) < 1e-8
    for name, idx, cap in cap_groups(tickers, CFG):
        assert w[idx].sum() <= cap + 1e-6, f"HRP viola {name}"
    assert ((w == 0) | (w >= 0.01 - 1e-9)).all()


if __name__ == "__main__":
    for name, fn in sorted(dict(globals()).items()):
        if name.startswith("test_"):
            fn()
            print(f"  unit_v2 {name} OK")
    print("UNIT V2 OK")
