"""Walk-forward: rebalanceo mensual, ventana rodante 3 años y expandible.
Entre rebalanceos los pesos DERIVAN con los precios (buy-and-hold mensual,
no rebalanceo diario implícito). Costo por operación: (5+5) bps sobre el
nocional operado sum(|w_objetivo − w_derivado|), cargado el primer día.
Sin look-ahead: en cada rebalanceo solo se usa información anterior."""
from __future__ import annotations

import numpy as np
import pandas as pd

from .covariance import estimate_cov, estimate_mu
from .optimize import OPTIMIZERS, utility
from .optimize_cvxpy import mean_cvar_cvxpy, nco_cvxpy, robust_cvxpy, utility_cvxpy
from .regime import probs_at, regime_covariance, vol_target_weights
from .stats_eda import _excess_returns, perf_metrics

TD = 252


def _rf_at(rf, date: pd.Timestamp, fallback: float) -> float:
    """rf anual conocido ANTES de `date` (estrictamente anterior: sin
    look-ahead). rf escalar se devuelve tal cual."""
    if isinstance(rf, pd.Series):
        past = rf[rf.index < date].dropna()
        return float(past.iloc[-1]) if len(past) else fallback
    return float(rf)


def _strategy_weights(s, mu, cov, tickers, cfg, rf_t, train, w_drift,
                      params, cov_regime=None):
    """Despacha una estrategia. w_drift = pesos derivados conocidos antes
    del rebalanceo (causal): entra como w_prev en penalizaciones cvxpy.
    Estrategias fase 3: perfil_<p>_cvxpy, robusto_<p>, mean_cvar, nco.
    Si optimizer.engine=cvxpy, perfil_<p> usa el motor cvxpy."""
    lam_mod = cfg["profiles"]["moderado"]
    # fase 4: variantes de régimen/vol-target sobre perfil_moderado, y
    # aplicación a perfil_moderado si los defaults de config se habilitan
    rcfg = cfg.get("regime", {}) or {}
    use_regime = s in ("perfil_moderado_regime",
                       "perfil_moderado_regime_voltarget") or (
        s == "perfil_moderado" and rcfg.get("enabled"))
    use_vt = s in ("perfil_moderado_voltarget",
                   "perfil_moderado_regime_voltarget") or (
        s == "perfil_moderado" and rcfg.get("vol_target_enabled"))
    if s.startswith("perfil_moderado_") and (use_regime or use_vt):
        cov_use = cov_regime if (use_regime and cov_regime is not None) else cov
        w = utility(mu, cov_use, tickers, cfg, lam_mod)
        if use_vt:
            w, _s = vol_target_weights(
                w, cov_use, tickers, cfg,
                safe=rcfg.get("safe_asset", "SHY"))
        return w
    if s.startswith("perfil_") and s.endswith("_cvxpy"):
        lam = cfg["profiles"][s.removeprefix("perfil_").removesuffix("_cvxpy")]
        return utility_cvxpy(mu, cov, tickers, cfg, lam, w_prev=w_drift,
                             **params)
    if s == "perfil_moderado" and (use_regime or use_vt):
        cov_use = cov_regime if (use_regime and cov_regime is not None) else cov
        w = utility(mu, cov_use, tickers, cfg, lam_mod)
        if use_vt:
            w, _s = vol_target_weights(
                w, cov_use, tickers, cfg,
                safe=rcfg.get("safe_asset", "SHY"))
        return w
    if s.startswith("perfil_"):
        lam = cfg["profiles"][s.removeprefix("perfil_")]
        if (cfg.get("optimizer", {}) or {}).get("engine") == "cvxpy":
            return utility_cvxpy(mu, cov, tickers, cfg, lam,
                                 w_prev=w_drift, **params)
        return utility(mu, cov, tickers, cfg, lam)
    if s.startswith("cvxpy_"):  # alias ablación: moderado cvxpy con params
        return utility_cvxpy(mu, cov, tickers, cfg, lam_mod,
                             w_prev=w_drift, **params)
    if s.startswith("robusto"):
        lam = cfg["profiles"][s.removeprefix("robusto_")] \
            if s.startswith("robusto_") else lam_mod
        return robust_cvxpy(mu, cov, tickers, cfg, lam, w_prev=w_drift,
                            n_obs=len(train), **params)
    if s == "mean_cvar":
        return mean_cvar_cvxpy(mu, cov, tickers, cfg, rf=rf_t,
                               returns=train, w_prev=w_drift, **params)
    if s == "nco":
        return nco_cvxpy(mu, cov, tickers, cfg, w_prev=w_drift, **params)
    fn = OPTIMIZERS[s]
    return fn(mu, cov, tickers, cfg, rf_t) if s == "max_sharpe" \
        else fn(mu, cov, tickers, cfg)


def walk_forward(returns: pd.DataFrame, tickers: list[str], cfg: dict,
                 rf, window: str = "rolling", mu_method: str | None = None,
                 cov_method: str | None = None,
                 strategies: list[str] | None = None,
                 strategy_params: dict | None = None,
                 regime: dict | None = None) -> dict:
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
    if strategies is None:
        strategies = list(OPTIMIZERS) + [f"perfil_{k}" for k in cfg["profiles"]]
    daily = {s: pd.Series(dtype=float) for s in strategies}
    turnover = {s: [] for s in strategies}
    weights_hist = {s: [] for s in strategies}
    # holdings normalizados al inicio de cada segmento; derivan con precios
    holdings = {s: np.zeros(len(tickers)) for s in strategies}
    for i, date in enumerate(rebalance_dates):
        end = rets.index.get_loc(date)
        start = max(0, end - 3 * TD) if window == "rolling" else 0
        train = rets.iloc[start:end]
        rf_t = _rf_at(rf, date, cfg.get("risk_free_fallback", 0.04))
        cov = estimate_cov(train, cfg, method=cov_method)
        mu = estimate_mu(train, cfg, rf_t, cov=cov, method=mu_method)
        cov_regime = None
        if regime is not None:
            p_now = probs_at(regime, date)
            if p_now is not None:
                cov_regime = regime_covariance(train[tickers], regime,
                                               p_now, cov, cfg)
        nxt = rebalance_dates[i + 1] if i + 1 < len(rebalance_dates) else rets.index[-1]
        seg = rets.loc[date:nxt]
        if i + 1 < len(rebalance_dates):
            seg = seg.iloc[:-1]
        for s in strategies:
            h = holdings[s]
            w_drift = h / h.sum() if h.sum() > 0 else np.zeros(len(tickers))
            params = (strategy_params or {}).get(s, {})
            w = _strategy_weights(s, mu, cov, tickers, cfg, rf_t, train,
                                  w_drift, params, cov_regime=cov_regime)
            traded = float(np.abs(w - w_drift).sum())   # nocional operado
            turnover[s].append(traded / 2)              # rotación (una vía)
            weights_hist[s].append(pd.Series(w, index=tickers, name=date))
            # deriva: holdings evolucionan con retornos diarios del segmento
            growth = np.cumprod(1 + seg.values, axis=0)          # (días, activos)
            port_growth = growth @ w                             # valor / inicial
            seg_ret = np.empty(len(seg))
            if len(seg):
                seg_ret[0] = port_growth[0] - 1 - traded * cost_rate
                if len(seg) > 1:
                    seg_ret[1:] = port_growth[1:] / port_growth[:-1] - 1
            daily[s] = pd.concat([daily[s], pd.Series(seg_ret, index=seg.index)])
            holdings[s] = w * growth[-1] if len(seg) else w
    return {"daily": daily, "turnover": turnover, "weights": weights_hist}


def sharpe_diff_ci(daily: dict[str, pd.Series], rf, cfg: dict,
                   base: str = "equal_weight", n_boot: int = 2000,
                   block: int = 21) -> pd.DataFrame:
    """IC 95% (block bootstrap PAREADO) de Sharpe(estrategia) − Sharpe(1/N).

    Mismos bloques remuestreados para estrategia y base: preserva la
    correlación entre ambas. Exceso sobre rf diario. Semilla del config."""
    if base not in daily:
        return pd.DataFrame()
    df = pd.DataFrame(daily).dropna()
    excess = {c: _excess_returns(df[c], rf).values for c in df.columns}
    T = len(df)
    rng = np.random.default_rng(cfg["seed"])
    n_blocks = int(np.ceil(T / block))
    starts = rng.integers(0, T - block + 1, size=(n_boot, n_blocks))
    idx = (starts[:, :, None] + np.arange(block)).reshape(n_boot, -1)[:, :T]
    def sharpe_boot(x: np.ndarray) -> np.ndarray:
        xb = x[idx]
        return xb.mean(axis=1) / xb.std(axis=1, ddof=1) * np.sqrt(TD)
    base_boot = sharpe_boot(excess[base])
    rows = {}
    for c in df.columns:
        if c == base:
            rows[c] = {"sharpe_diff_vs_ew": 0.0, "ic95_lo": 0.0, "ic95_hi": 0.0}
            continue
        diff = sharpe_boot(excess[c]) - base_boot
        point = float(excess[c].mean() / excess[c].std(ddof=1) * np.sqrt(TD)
                      - excess[base].mean() / excess[base].std(ddof=1) * np.sqrt(TD))
        rows[c] = {"sharpe_diff_vs_ew": point,
                   "ic95_lo": float(np.percentile(diff, 2.5)),
                   "ic95_hi": float(np.percentile(diff, 97.5))}
    return pd.DataFrame(rows).T


def summarize_backtest(bt: dict, benchmarks: dict[str, pd.Series],
                       rf, cfg: dict | None = None) -> pd.DataFrame:
    rows = {}
    for s, r in bt["daily"].items():
        m = perf_metrics(r, rf)
        m["rotacion_mensual_media"] = float(np.mean(bt["turnover"][s]))
        wh = pd.DataFrame(bt["weights"][s])
        m["estabilidad_pesos"] = float(1 - wh.diff().abs().sum(axis=1).mean() / 2)
        rows[s] = m
    for name, r in benchmarks.items():
        rows[name] = perf_metrics(r, rf)
    out = pd.DataFrame(rows).T
    if cfg is not None:
        # incertidumbre: no altera pesos ni retornos, solo añade columnas
        ci = sharpe_diff_ci({**bt["daily"], **benchmarks}, rf, cfg)
        out = out.join(ci)
    return out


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
