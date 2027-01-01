"""Walk-forward: rebalanceo mensual, ventana rodante 3 años y expandible.
Entre rebalanceos los pesos DERIVAN con los precios (buy-and-hold mensual,
no rebalanceo diario implícito). Costo por operación: (5+5) bps sobre el
nocional operado sum(|w_objetivo − w_derivado|), cargado el primer día.
Sin look-ahead: en cada rebalanceo solo se usa información anterior.

v2 fase 5: no-trade zones (tau), retornos brutos + nocional operado por
rebalanceo (para costo breakeven vs 1/N), Deflated Sharpe Ratio
(Bailey & Lopez de Prado) e IC95/p por bootstrap estacionario
(Politis-Romano) como contraste del block bootstrap pareado v1."""
from __future__ import annotations

import logging

import numpy as np
import pandas as pd
from scipy import stats

_log = logging.getLogger(__name__)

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
                 regime: dict | None = None,
                 no_trade_tau: float | None = None) -> dict:
    """Devuelve retornos diarios OOS por optimizador + rotación y pesos.

    rf: escalar anual o serie anual (^IRX/100). En cada rebalanceo solo se
    usa el último ^IRX anterior a esa fecha (nunca el valor actual/futuro,
    que era el sesgo anterior: rf de hoy aplicado a todo el historial).

    no_trade_tau (fase 5): si max|w_derivado - w_objetivo| <= tau no se
    opera (se mantiene el peso derivado, costo 0). None = config
    validation.no_trade_tau (default 0 = rebalancear siempre, v1).
    Devuelve ademas daily_gross (sin costos), traded (nocional
    sum|dw| por rebalanceo) y opero (bool por rebalanceo)."""
    if no_trade_tau is None:
        no_trade_tau = float((cfg.get("validation", {}) or {})
                             .get("no_trade_tau", 0.0) or 0.0)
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
    daily_gross = {s: pd.Series(dtype=float) for s in strategies}
    traded_hist = {s: [] for s in strategies}
    opero_hist = {s: [] for s in strategies}
    turnover = {s: [] for s in strategies}
    weights_hist = {s: [] for s in strategies}
    # holdings normalizados al inicio de cada segmento; derivan con precios
    holdings = {s: np.zeros(len(tickers)) for s in strategies}
    fallos: dict[str, dict] = {}  # estrategia -> {fecha, motivo} (Fase 0)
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
            if s in fallos:  # fallida antes: NaN explícito, sin reintentar
                traded_hist[s].append((date, np.nan))
                opero_hist[s].append(False)
                turnover[s].append(np.nan)
                weights_hist[s].append(pd.Series(
                    np.nan, index=tickers, name=date))
                nan_seg = pd.Series(np.nan, index=seg.index)
                daily[s] = pd.concat([daily[s], nan_seg])
                daily_gross[s] = pd.concat([daily_gross[s], nan_seg])
                continue
            try:
                w = _strategy_weights(s, mu, cov, tickers, cfg, rf_t, train,
                                      w_drift, params, cov_regime=cov_regime)
                w = np.asarray(w, dtype=float)
                if not np.isfinite(w).all() or w.sum() <= 0:
                    raise RuntimeError("pesos no finitos o suma <= 0")
            except Exception as e:  # noqa: BLE001 - registrado, no silencioso
                motivo = f"{type(e).__name__}: {e}"
                fallos[s] = {"fecha": str(pd.Timestamp(date).date()),
                             "motivo": motivo}
                _log.warning("Estrategia %s falló en %s: %s (queda NaN, "
                             "el resto de la corrida sigue)", s, date, motivo)
                traded_hist[s].append((date, np.nan))
                opero_hist[s].append(False)
                turnover[s].append(np.nan)
                weights_hist[s].append(pd.Series(
                    np.nan, index=tickers, name=date))
                nan_seg = pd.Series(np.nan, index=seg.index)
                daily[s] = pd.concat([daily[s], nan_seg])
                daily_gross[s] = pd.concat([daily_gross[s], nan_seg])
                holdings[s] = np.zeros(len(tickers))
                continue
            # no-trade zone (fase 5): desviacion maxima pequena -> no operar
            opero = True
            if (no_trade_tau > 0 and h.sum() > 0
                    and float(np.abs(w - w_drift).max()) <= no_trade_tau):
                w = w_drift.copy()
                opero = False
            traded = float(np.abs(w - w_drift).sum())   # nocional operado
            traded_hist[s].append((date, traded))
            opero_hist[s].append(opero)
            turnover[s].append(traded / 2)  # UNA VÍA: (1/2)Σ|Δw| (ver doc)
            weights_hist[s].append(pd.Series(w, index=tickers, name=date))
            # deriva: holdings evolucionan con retornos diarios del segmento
            growth = np.cumprod(1 + seg.values, axis=0)          # (días, activos)
            port_growth = growth @ w                             # valor / inicial
            seg_ret = np.empty(len(seg))
            seg_gross = np.empty(len(seg))
            if len(seg):
                seg_gross[0] = port_growth[0] - 1
                seg_ret[0] = seg_gross[0] - traded * cost_rate
                if len(seg) > 1:
                    seg_gross[1:] = port_growth[1:] / port_growth[:-1] - 1
                    seg_ret[1:] = seg_gross[1:]
            daily[s] = pd.concat([daily[s], pd.Series(seg_ret, index=seg.index)])
            daily_gross[s] = pd.concat(
                [daily_gross[s], pd.Series(seg_gross, index=seg.index)])
            holdings[s] = w * growth[-1] if len(seg) else w
    return {"daily": daily, "daily_gross": daily_gross,
            "turnover": turnover, "weights": weights_hist,
            "traded": {s: pd.Series(dict(v)) for s, v in traded_hist.items()},
            "opero": opero_hist, "no_trade_tau": no_trade_tau,
            "fallos": fallos}


def sharpe_diff_ci(daily: dict[str, pd.Series], rf, cfg: dict,
                   base: str = "equal_weight", n_boot: int = 2000,
                   block: int = 21) -> pd.DataFrame:
    """IC 95% (block bootstrap PAREADO) de Sharpe(estrategia) − Sharpe(1/N).

    Mismos bloques remuestreados para estrategia y base: preserva la
    correlación entre ambas. Exceso sobre rf diario. Semilla del config."""
    if base not in daily:
        return pd.DataFrame()
    df = pd.DataFrame({k: v for k, v in daily.items()
                       if v.notna().sum() > 20}).dropna()
    if base not in df.columns or len(df) < 20:
        return pd.DataFrame()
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
        fallo = (bt.get("fallos") or {}).get(s)
        if fallo:  # fila NaN + motivo: nunca métricas de una serie truncada
            rows[s] = {"estado": "fallida", "fallo_fecha": fallo["fecha"],
                       "fallo_motivo": fallo["motivo"],
                       "n_rebalanceos": len(bt["turnover"][s])}
            continue
        m = perf_metrics(r, rf)
        m["estado"] = "ok"
        m["rotacion_mensual_media"] = float(np.mean(bt["turnover"][s]))
        # turnover anualizado UNA VÍA = media mensual de (1/2)Σ|Δw| * 12
        m["turnover_anual"] = m["rotacion_mensual_media"] * 12
        m["n_rebalanceos"] = len(bt["turnover"][s])
        if bt.get("opero", {}).get(s):
            m["pct_rebalanceos_sin_operar"] = float(
                1 - np.mean(bt["opero"][s]))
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


# --- Fase 5: Deflated Sharpe, bootstrap estacionario, breakeven ----------

def deflated_sharpe_ratio(excess_daily, n_trials: int,
                          trial_sharpe_var: float | None = None) -> dict:
    """Deflated Sharpe Ratio (Bailey & Lopez de Prado, 2014).

    PSR(SR*) = Phi( (SR - SR*) sqrt(T-1) /
                    sqrt(1 - skew*SR + (kurt-1)/4 * SR^2) )
    con SR diario, kurt no-exceso. El umbral SR0 es el Sharpe maximo
    esperado bajo H0 (SR verdadero 0) tras N ensayos:
      SR0 = sqrt(V) [(1-gamma) Phi^-1(1-1/N) + gamma Phi^-1(1-1/(N e))]
    V = varianza de los Sharpe diarios entre las configuraciones
    evaluadas (trial_sharpe_var); si no se pasa, se estima con la
    varianza asintotica del estimador de SR. DSR = PSR(SR0): prob. de
    que el Sharpe verdadero supere lo que la seleccion entre N ensayos
    produciria por azar. No corrige sesgo de supervivencia ni una sola
    trayectoria historica: solo seleccion multiple."""
    x = np.asarray(pd.Series(excess_daily).dropna(), dtype=float)
    T = len(x)
    sd = x.std(ddof=1)
    sr = float(x.mean() / sd) if sd > 0 else 0.0
    skew = float(stats.skew(x)) if T > 2 else 0.0
    kurt = float(stats.kurtosis(x, fisher=False)) if T > 3 else 3.0
    denom = np.sqrt(max(1 - skew * sr + (kurt - 1) / 4 * sr ** 2, 1e-12))
    if trial_sharpe_var is None:
        trial_sharpe_var = float(denom ** 2 / max(T - 1, 1))
    gamma = 0.5772156649015329  # Euler-Mascheroni
    n = max(int(n_trials), 1)
    if n == 1:
        sr0 = 0.0
    else:
        sr0 = float(np.sqrt(max(trial_sharpe_var, 0.0)) * (
            (1 - gamma) * stats.norm.ppf(1 - 1 / n)
            + gamma * stats.norm.ppf(1 - 1 / (n * np.e))))
    dsr = float(stats.norm.cdf((sr - sr0) * np.sqrt(max(T - 1, 1)) / denom))
    psr0 = float(stats.norm.cdf(sr * np.sqrt(max(T - 1, 1)) / denom))
    return {"dsr": dsr, "psr_vs_0": psr0, "sharpe_anual": sr * np.sqrt(TD),
            "sr0_anual": sr0 * np.sqrt(TD), "n_trials": n, "T_dias": T,
            "skew": skew, "kurtosis_exceso": kurt - 3,
            "var_sharpe_ensayos_diaria": float(trial_sharpe_var)}


def dsr_table(daily: dict[str, pd.Series], rf, cfg: dict) -> pd.DataFrame:
    """DSR por estrategia con N y V del REGISTRO de experimentos
    (Fase 0 v3): N = configuraciones distintas evaluadas OOS
    (reports/experiment_registry.jsonl, ver src/registry.py), V =
    varianza de los Sharpe de esos ensayos. Columnas legacy reproducen
    el cálculo anterior (N=35 de memoria, V de la tabla final) para
    mostrar antes/después sin reescribir la historia. Si el registro no
    existe, cae al conteo de config etiquetado dsr_fuente=
    fallback_config. Sensibilidad dsr_n* usa la V honesta.
    Nota: DSR se reporta por estrategia como diagnóstico; el uso
    estricto de Bailey-López de Prado es sobre el máximo seleccionado,
    y no corrige sesgo de supervivencia (auditoría §3.4)."""
    from .registry import dsr_inputs
    vcfg = cfg.get("validation", {}) or {}
    excess = {k: _excess_returns(v.dropna(), rf) for k, v in daily.items()
              if len(v.dropna()) > 20}
    srs = {k: float(e.mean() / e.std(ddof=1)) for k, e in excess.items()
           if e.std(ddof=1) > 0}
    var_legacy = float(np.var(list(srs.values()), ddof=1)) \
        if len(srs) > 1 else None
    n_legacy = int(vcfg.get("dsr_legacy_trials",
                            vcfg.get("dsr_trials", 35)))
    reg = dsr_inputs(cfg)
    if reg:
        n_honesto, var_honesta, fuente = (reg["n_trials"],
                                          reg["var_sharpe_diaria"],
                                          "registro")
    else:
        n_honesto, var_honesta, fuente = n_legacy, var_legacy, \
            "fallback_config_sin_registro"
    rows = {}
    for k, e in excess.items():
        r = deflated_sharpe_ratio(e, n_honesto, trial_sharpe_var=var_honesta)
        leg = deflated_sharpe_ratio(e, n_legacy, trial_sharpe_var=var_legacy)
        r["dsr_legacy"] = leg["dsr"]
        r["sr0_legacy_anual"] = leg["sr0_anual"]
        r["n_trials_legacy"] = n_legacy
        r["var_sharpe_legacy_diaria"] = var_legacy
        r["dsr_fuente"] = fuente
        for n_sens in vcfg.get("dsr_trials_sensibilidad", []):
            r[f"dsr_n{int(n_sens)}"] = deflated_sharpe_ratio(
                e, int(n_sens), trial_sharpe_var=var_honesta)["dsr"]
        rows[k] = r
    return pd.DataFrame(rows).T


def stationary_bootstrap_indices(T: int, mean_block: float, n_boot: int,
                                 rng: np.random.Generator) -> np.ndarray:
    """Indices Politis-Romano: longitudes de bloque geometricas con media
    mean_block (prob. de reinicio p=1/mean_block), wrap-around circular.
    La serie remuestreada es estacionaria, a diferencia del block fijo."""
    p = 1.0 / max(float(mean_block), 1.0)
    idx = np.empty((n_boot, T), dtype=int)
    idx[:, 0] = rng.integers(0, T, size=n_boot)
    for t in range(1, T):
        reinicia = rng.random(n_boot) < p
        idx[:, t] = np.where(reinicia, rng.integers(0, T, size=n_boot),
                             (idx[:, t - 1] + 1) % T)
    return idx


def sharpe_diff_ci_stationary(daily: dict[str, pd.Series], rf, cfg: dict,
                              base: str = "equal_weight") -> pd.DataFrame:
    """IC95 y p-valor (percentil, bilateral) de Sharpe - Sharpe(base) con
    bootstrap estacionario pareado (mismos indices para ambas series).
    Contraste del block bootstrap fijo v1: si ambos IC incluyen 0, la
    conclusion no depende del esquema de remuestreo."""
    if base not in daily:
        return pd.DataFrame()
    vcfg = cfg.get("validation", {}) or {}
    n_boot = int(vcfg.get("bootstrap_reps", 2000))
    mean_block = float(vcfg.get("stationary_mean_block", 21))
    df = pd.DataFrame({k: v for k, v in daily.items()
                       if v.notna().sum() > 20}).dropna()
    if base not in df.columns or len(df) < 20:
        return pd.DataFrame()
    excess = {c: _excess_returns(df[c], rf).values for c in df.columns}
    T = len(df)
    rng = np.random.default_rng(cfg["seed"] + 5)  # semilla distinta, fija
    idx = stationary_bootstrap_indices(T, mean_block, n_boot, rng)

    def sharpe_boot(x):
        xb = x[idx]
        return xb.mean(axis=1) / xb.std(axis=1, ddof=1) * np.sqrt(TD)

    base_boot = sharpe_boot(excess[base])
    rows = {}
    for c in df.columns:
        if c == base:
            rows[c] = {"sharpe_diff_vs_ew": 0.0, "ic95_lo_stat": 0.0,
                       "ic95_hi_stat": 0.0, "p_valor_stat": 1.0}
            continue
        diff = sharpe_boot(excess[c]) - base_boot
        point = float(excess[c].mean() / excess[c].std(ddof=1) * np.sqrt(TD)
                      - excess[base].mean() / excess[base].std(ddof=1)
                      * np.sqrt(TD))
        p = 2 * min(float((diff <= 0).mean()), float((diff >= 0).mean()))
        rows[c] = {"sharpe_diff_vs_ew": point,
                   "ic95_lo_stat": float(np.percentile(diff, 2.5)),
                   "ic95_hi_stat": float(np.percentile(diff, 97.5)),
                   "p_valor_stat": min(p, 1.0)}
    return pd.DataFrame(rows).T


def _net_at_cost(gross: pd.Series, traded: pd.Series, cost: float) -> pd.Series:
    """Serie neta exacta (modelo del walk-forward) a un costo por nocional:
    el primer dia de cada segmento resta traded * cost."""
    out = gross.copy()
    tr = traded.reindex(out.index).fillna(0.0)
    return out - tr * cost


def breakeven_cost_bps(gross: pd.Series, traded: pd.Series,
                       gross_base: pd.Series, traded_base: pd.Series,
                       rf, cfg: dict) -> dict:
    """Costo por nocional operado (bps) al que Sharpe(estrategia) =
    Sharpe(1/N), cobrando el mismo costo a ambas, resuelto sobre las
    series brutas OOS y el nocional operado por rebalanceo (exacto en el
    modelo de costos del walk-forward, no aproximacion lineal).

    Negativo = ni a costo cero alcanza a 1/N: requeriria un subsidio de
    |bps| por nocional. Sin raiz en [-200, 200] bps -> nan documentado."""
    idx = gross.index.intersection(gross_base.index)
    g, gb = gross.loc[idx], gross_base.loc[idx]
    tr, trb = traded, traded_base

    def sharpe(r):
        e = _excess_returns(r, rf)
        return float(e.mean() / e.std(ddof=1) * np.sqrt(TD)) \
            if e.std(ddof=1) > 0 else np.nan

    def diff(cost):
        return sharpe(_net_at_cost(g, tr, cost)) \
            - sharpe(_net_at_cost(gb, trb, cost))

    grid = np.linspace(-0.02, 0.02, 161)
    vals = [diff(c) for c in grid]
    actual = (cfg["transaction_cost_bps"] + cfg["slippage_bps"]) / 1e4
    raices = []
    for i in range(len(grid) - 1):
        if np.isfinite(vals[i]) and np.isfinite(vals[i + 1]) \
                and vals[i] == 0:
            raices.append(grid[i])
        elif np.isfinite(vals[i]) and np.isfinite(vals[i + 1]) \
                and vals[i] * vals[i + 1] < 0:
            a, b, fa = grid[i], grid[i + 1], vals[i]
            for _ in range(60):  # biseccion
                m = (a + b) / 2
                fm = diff(m)
                if fa * fm <= 0:
                    b = m
                else:
                    a, fa = m, fm
            raices.append((a + b) / 2)
    if not raices:
        return {"breakeven_bps_vs_ew": np.nan,
                "nota": "sin raiz en [-200,200] bps",
                "sharpe_bruto": sharpe(g), "sharpe_bruto_ew": sharpe(gb),
                "diff_sharpe_costo_actual": diff(actual)}
    raiz = min(raices, key=lambda c: abs(c - actual))
    nota = ("ya por debajo de 1/N a costo cero (subsidio requerido)"
            if raiz < 0 else "costo maximo para empatar a 1/N en Sharpe")
    return {"breakeven_bps_vs_ew": float(raiz * 1e4), "nota": nota,
            "sharpe_bruto": sharpe(g), "sharpe_bruto_ew": sharpe(gb),
            "diff_sharpe_costo_actual": diff(actual)}
