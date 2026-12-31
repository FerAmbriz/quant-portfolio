"""Análisis estadístico exploratorio por activo. No se asume normalidad."""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy import stats
from statsmodels.stats.diagnostic import acorr_ljungbox, het_arch
from statsmodels.tsa.stattools import adfuller, kpss

TRADING_DAYS = 252


def max_drawdown(prices: pd.Series) -> float:
    dd = prices / prices.cummax() - 1.0
    return float(dd.min())


def asset_stats(returns: pd.DataFrame, prices: pd.DataFrame, rf: float,
                benchmark: str = "SPY") -> pd.DataFrame:
    rows = {}
    bench = returns[benchmark]
    for t in returns.columns:
        r = returns[t].dropna()
        p = prices[t].dropna()
        ann_ret = float((1 + r).prod() ** (TRADING_DAYS / len(r)) - 1)
        ann_vol = float(r.std() * np.sqrt(TRADING_DAYS))
        downside = r[r < 0].std() * np.sqrt(TRADING_DAYS)
        gains, losses = r[r > 0].sum(), -r[r < 0].sum()
        mdd = max_drawdown(p)
        both = pd.concat([r, bench], axis=1).dropna()
        beta = float(np.cov(both.iloc[:, 0], both.iloc[:, 1])[0, 1] / both.iloc[:, 1].var())
        alpha = float((both.iloc[:, 0].mean() - beta * both.iloc[:, 1].mean()) * TRADING_DAYS)
        jb = stats.jarque_bera(r)
        try:
            adf_p = float(adfuller(r, autolag="AIC")[1])
        except Exception:
            adf_p = np.nan
        try:
            kpss_p = float(kpss(r, regression="c", nlags="auto")[1])
        except Exception:
            kpss_p = np.nan
        try:
            lb_p = float(acorr_ljungbox(r, lags=[10], return_df=True)["lb_pvalue"].iloc[0])
        except Exception:
            lb_p = np.nan
        try:
            arch_p = float(het_arch(r, nlags=5)[1])
        except Exception:
            arch_p = np.nan
        rows[t] = {
            "obs": len(r), "ret_anual": ann_ret, "vol_anual": ann_vol,
            "media_diaria": float(r.mean()), "mediana_diaria": float(r.median()),
            "skew": float(r.skew()), "kurtosis_exceso": float(r.kurtosis()),
            "p5_diario": float(r.quantile(0.05)), "p95_diario": float(r.quantile(0.95)),
            "min_diario": float(r.min()), "max_diario": float(r.max()),
            "max_drawdown": mdd,
            "sharpe": (ann_ret - rf) / ann_vol if ann_vol else np.nan,
            "sortino": (ann_ret - rf) / downside if downside else np.nan,
            "calmar": ann_ret / abs(mdd) if mdd else np.nan,
            "omega": float(gains / losses) if losses else np.nan,
            "beta_spy": beta, "alpha_anual": alpha,
            "jb_p": float(jb.pvalue), "adf_p": adf_p, "kpss_p": kpss_p,
            "ljungbox10_p": lb_p, "archlm5_p": arch_p,
        }
    return pd.DataFrame(rows).T


def _excess_returns(r: pd.Series, rf) -> pd.Series:
    """Retornos diarios en exceso sobre rf. rf puede ser escalar anual o
    serie anual (^IRX/100) alineada por fecha: se usa el último valor
    conocido en cada día (ffill, nunca futuro)."""
    if isinstance(rf, pd.Series):
        rf_d = rf.reindex(r.index).ffill()
        if rf_d.isna().any():  # antes del primer dato: primer valor conocido
            rf_d = rf_d.bfill()
        return r - rf_d / TRADING_DAYS
    return r - float(rf) / TRADING_DAYS


def perf_metrics(daily_ret: pd.Series, rf) -> dict:
    """Sharpe/Sortino sobre retornos diarios en exceso (rf escalar anual o
    serie diaria de rf anual). Sortino: desviación a la baja del exceso."""
    r = daily_ret.dropna()
    if len(r) < 20:
        return {}
    years = len(r) / TRADING_DAYS
    cagr = float((1 + r).prod() ** (1 / years) - 1)
    vol = float(r.std() * np.sqrt(TRADING_DAYS))
    curve = (1 + r).cumprod()
    mdd = float((curve / curve.cummax() - 1).min())
    excess = _excess_returns(r, rf)
    downside = float(np.sqrt((np.minimum(excess, 0) ** 2).mean())
                     * np.sqrt(TRADING_DAYS))
    return {
        "cagr": cagr, "vol": vol,
        "sharpe": float(excess.mean() / excess.std() * np.sqrt(TRADING_DAYS))
        if excess.std() else np.nan,
        "sortino": float(excess.mean() * TRADING_DAYS / downside)
        if downside else np.nan,
        "max_drawdown": mdd,
        "calmar": cagr / abs(mdd) if mdd else np.nan,
        "ret_acumulado": float(curve.iloc[-1] - 1),
    }
