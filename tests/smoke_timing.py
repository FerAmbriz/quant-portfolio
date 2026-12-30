#!/usr/bin/env python3
"""Smoke tests del módulo timing: rangos, probabilidades, sin look-ahead."""
import sys
from pathlib import Path
import numpy as np
import pandas as pd
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.timing import GaussianHMM, seasonality_score_at, trend_score

rng = np.random.default_rng(0)
X = np.vstack([rng.normal(0, 0.5, (300, 2)), rng.normal(2, 1.0, (100, 2))])
hmm = GaussianHMM(k=3, seed=1).fit(X)
probs = hmm.filtered_probs(X)
assert np.allclose(probs.sum(axis=1), 1, atol=1e-6), "probs HMM no suman 1"
assert (probs >= -1e-9).all() and np.isfinite(probs).all()

idx = pd.bdate_range("2020-01-01", periods=600)
price = pd.Series(100 * np.exp(np.cumsum(rng.normal(0.0005, 0.01, 600))), index=idx)
full = trend_score(price)
trunc = trend_score(price.iloc[:400])
assert np.allclose(full.iloc[300:400], trunc.iloc[300:400], equal_nan=True), \
    "trend_score usa futuro (look-ahead)"

mret = pd.Series(rng.normal(0.01, 0.04, 120),
                 index=pd.date_range("2015-01-31", periods=120, freq="ME"))
t = pd.Timestamp("2022-06-30")
a = seasonality_score_at(mret, t)
mret2 = mret.copy(); mret2.iloc[-12:] = 5.0  # futuro extremo no debe afectar
assert a == seasonality_score_at(mret2, t), "estacionalidad usa futuro"
assert 0 <= a <= 100

rep = sorted((ROOT / "reports").glob("*/timing_score_history.csv"))[-1]
h = pd.read_csv(rep, index_col=0)
assert h["score"].between(0, 100).all() and h["score"].notna().all()
assert np.allclose(h[["p_calma", "p_transicion", "p_estres"]].sum(axis=1), 1, atol=1e-6)
print(f"SMOKE TIMING OK — {rep.parent.name}: probs suman 1, score en [0,100], sin look-ahead")
