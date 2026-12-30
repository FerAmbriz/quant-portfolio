"""Riesgo: VaR/CVaR (histórico, paramétrico), contribuciones, estrés histórico."""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy import stats


def var_cvar_historical(port_ret: pd.Series, levels=(0.95, 0.99)) -> dict:
    out = {}
    for lv in levels:
        q = port_ret.quantile(1 - lv)
        out[f"var{int(lv*100)}_hist_1d"] = float(-q)
        out[f"cvar{int(lv*100)}_hist_1d"] = float(-port_ret[port_ret <= q].mean())
    return out


def var_cvar_parametric(mu_ann: float, vol_ann: float, levels=(0.95, 0.99)) -> dict:
    mu_d, vol_d = mu_ann / 252, vol_ann / np.sqrt(252)
    out = {}
    for lv in levels:
        z = stats.norm.ppf(lv)
        out[f"var{int(lv*100)}_param_1d"] = float(-(mu_d - z * vol_d))
        out[f"cvar{int(lv*100)}_param_1d"] = float(
            -(mu_d - vol_d * stats.norm.pdf(z) / (1 - lv)))
    return out


def risk_contributions(w: np.ndarray, cov: pd.DataFrame) -> pd.Series:
    S = cov.values
    vol = np.sqrt(w @ S @ w)
    mrc = (S @ w) / vol
    crc = w * mrc
    return pd.Series(crc / crc.sum(), index=cov.index, name="contrib_riesgo")


def ulcer_index(port_ret: pd.Series) -> float:
    curve = (1 + port_ret).cumprod()
    dd_pct = (curve / curve.cummax() - 1) * 100
    return float(np.sqrt((dd_pct ** 2).mean()))


def stress_replay(returns: pd.DataFrame, w: pd.Series,
                  windows: dict[str, tuple[str, str]]) -> pd.DataFrame:
    rows = {}
    port = returns[w.index] @ w.values
    for name, (a, b) in windows.items():
        seg = port.loc[a:b]
        if len(seg) < 5:
            continue
        curve = (1 + seg).cumprod()
        rows[name] = {
            "retorno_periodo": float(curve.iloc[-1] - 1),
            "max_drawdown": float((curve / curve.cummax() - 1).min()),
            "peor_dia": float(seg.min()), "dias": len(seg),
        }
    return pd.DataFrame(rows).T
