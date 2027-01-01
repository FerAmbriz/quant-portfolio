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

# --- fase 4: truncamiento explícito (probs filtradas + pesos en t0 no
# cambian al correr hasta t1>t0; absorción/features sin look-ahead) ---
import yaml
from src.backtest import walk_forward
from src.regime import filtered_regime_probs, regime_features
cfg = yaml.safe_load((ROOT / "config.yaml").read_text())
rng2 = np.random.default_rng(7)
idx2 = pd.bdate_range("2016-01-01", periods=1750)
vol2 = np.where((np.arange(1750) // 300) % 2 == 0, 0.008, 0.024)
def _precio(mu_, sd_):
    return 100 * np.exp(np.cumsum(rng2.normal(mu_, sd_, 1750)))
prices2 = pd.DataFrame({
    "SPY": 100 * np.exp(np.cumsum(rng2.normal(0.0004, 1, 1750) * vol2)),
    "HYG": _precio(0.0002, 0.004), "IEF": _precio(0.0001, 0.003),
    "SHY": _precio(0.0001, 0.001), "TLT": _precio(0.0, 0.008),
    "GLD": _precio(0.0003, 0.009)}, index=idx2)
ctx2 = pd.DataFrame({"^VIX": 15 + 700 * vol2, "^TNX": 4.0, "^IRX": 3.0},
                    index=idx2)
feats2, _drop = regime_features(prices2, ctx2, cfg)
probs_full, _ = filtered_regime_probs(feats2, cfg)
t0 = probs_full.index[len(probs_full) // 2]
probs_trunc, _ = filtered_regime_probs(feats2.loc[:t0], cfg)
assert np.allclose(probs_full.loc[probs_trunc.index].values,
                   probs_trunc.values, atol=1e-10), \
    "p filtrada en t0 cambia al extender a t1 (look-ahead/suavizado)"
rets2 = prices2.pct_change().dropna()
tick2 = list(prices2.columns)
strats2 = ["perfil_moderado_regime_voltarget"]
bt_full = walk_forward(rets2, tick2, cfg, 0.04, strategies=strats2,
                       regime=probs_full)
bt_trunc = walk_forward(rets2.loc[:t0], tick2, cfg, 0.04,
                        strategies=strats2, regime=probs_trunc)
w_full = pd.DataFrame(bt_full["weights"][strats2[0]])
w_trunc = pd.DataFrame(bt_trunc["weights"][strats2[0]])
comun2 = w_trunc.index.intersection(w_full.index)
assert len(comun2) > 6
assert np.allclose(w_full.loc[comun2].values, w_trunc.loc[comun2].values,
                   atol=1e-10), "pesos en t0 cambian al extender a t1"

rep = sorted((ROOT / "reports").glob("*/timing_score_history.csv"))[-1]
h = pd.read_csv(rep, index_col=0)
assert h["score"].between(0, 100).all() and h["score"].notna().all()
assert np.allclose(h[["p_calma", "p_transicion", "p_estres"]].sum(axis=1), 1, atol=1e-6)
print(f"SMOKE TIMING OK — {rep.parent.name}: probs suman 1, score en [0,100], sin look-ahead, truncamiento fase4 OK")
