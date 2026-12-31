"""Walk-forward: rebalanceo mensual, ventana rodante 3 años y expandible,
costos aplicados sobre rotación. Sin look-ahead: en cada rebalanceo solo se
usa información anterior a esa fecha."""
from __future__ import annotations

import numpy as np
import pandas as pd

from .covariance import covariance_matrices, expected_returns
from .optimize import OPTIMIZERS, utility
from .stats_eda import perf_metrics

TD = 252


def _rf_at(rf, date: pd.Timestamp, fallback: float) -> float:
    """rf anual conocido ANTES de `date` (estrictamente anterior: sin
    look-ahead). rf escalar se devuelve tal cual."""
    if isinstance(rf, pd.Series):
        past = rf[rf.index < date].dropna()
        return float(past.iloc[-1]) if len(past) else fallback
    return float(rf)


def walk_forward(returns: pd.DataFrame, tickers: list[str], cfg: dict,
                 rf, window: str = "rolling") -> dict:
    """Devuelve retornos diarios OOS por optimizador + rotación y pesos.

    rf: escalar anual o serie anual (^IRX/100). En cada rebalanceo solo se
    usa el último ^IRX anterior a esa fecha (nunca el valor actual/futuro,
    que era el sesgo anterior: rf de hoy aplicado a todo el historial)."""
    rets = returns[tickers].dropna()
    min_hist = cfg["backtest_min_history_years"] * TD
    cost_rate = (cfg["transaction_cost_bps"] + cfg["slippage_bps"]) / 1e4
    rebalance_dates = rets.index[min_hist:].to_series().groupby(
        [rets.index[min_hist:].year, rets.index[min_hist:].month]).first().tolist()
    # optimizadores + perfiles utility() (conservador/moderado/agresivo):
    # añadir perfiles no altera pesos ni retornos de las demás estrategias
    strategies = list(OPTIMIZERS) + [f"perfil_{k}" for k in cfg["profiles"]]
    daily = {s: pd.Series(dtype=float) for s in strategies}
    turnover = {s: [] for s in strategies}
    weights_hist = {s: [] for s in strategies}
    prev_w = {s: np.zeros(len(tickers)) for s in strategies}
    for i, date in enumerate(rebalance_dates):
        end = rets.index.get_loc(date)
        start = max(0, end - 3 * TD) if window == "rolling" else 0
        train = rets.iloc[start:end]
        mu = expected_returns(train)
        cov = covariance_matrices(train)["ledoit_wolf"]
        nxt = rebalance_dates[i + 1] if i + 1 < len(rebalance_dates) else rets.index[-1]
        seg = rets.loc[date:nxt]
        if i + 1 < len(rebalance_dates):
            seg = seg.iloc[:-1]
        rf_t = _rf_at(rf, date, cfg.get("risk_free_fallback", 0.04))
        for s in strategies:
            if s.startswith("perfil_"):
                w = utility(mu, cov, tickers, cfg,
                            cfg["profiles"][s.removeprefix("perfil_")])
            else:
                fn = OPTIMIZERS[s]
                w = fn(mu, cov, tickers, cfg, rf_t) if s == "max_sharpe" else fn(mu, cov, tickers, cfg)
            turn = float(np.abs(w - prev_w[s]).sum() / 2)
            turnover[s].append(turn)
            weights_hist[s].append(pd.Series(w, index=tickers, name=date))
            seg_ret = seg.values @ w
            if len(seg_ret):
                seg_ret = seg_ret.copy()
                seg_ret[0] -= turn * cost_rate
            daily[s] = pd.concat([daily[s], pd.Series(seg_ret, index=seg.index)])
            prev_w[s] = w
    return {"daily": daily, "turnover": turnover, "weights": weights_hist}


def summarize_backtest(bt: dict, benchmarks: dict[str, pd.Series],
                       rf) -> pd.DataFrame:
    rows = {}
    for s, r in bt["daily"].items():
        m = perf_metrics(r, rf)
        m["rotacion_mensual_media"] = float(np.mean(bt["turnover"][s]))
        wh = pd.DataFrame(bt["weights"][s])
        m["estabilidad_pesos"] = float(1 - wh.diff().abs().sum(axis=1).mean() / 2)
        rows[s] = m
    for name, r in benchmarks.items():
        rows[name] = perf_metrics(r, rf)
    return pd.DataFrame(rows).T


def regime_split(port_ret: pd.Series, spy_ret: pd.Series,
                 vix: pd.Series, rf) -> pd.DataFrame:
    spy_price = (1 + spy_ret).cumprod()
    trend = spy_price > spy_price.rolling(200).mean()
    idx = port_ret.index.intersection(trend.dropna().index)
    regimes = pd.Series("lateral", index=idx)
    regimes[trend.loc[idx]] = "alcista"
    regimes[~trend.loc[idx]] = "bajista"
    if vix is not None and len(vix):
        v = vix.reindex(idx).ffill()
        regimes[v > 25] = "alta_volatilidad"
    rows = {}
    for reg in ["alcista", "bajista", "alta_volatilidad"]:
        seg = port_ret.loc[regimes[regimes == reg].index]
        if len(seg) > 20:
            rows[reg] = {**perf_metrics(seg, rf), "dias": len(seg),
                         "ret_medio_anualizado": float(seg.mean() * TD)}
    return pd.DataFrame(rows).T
