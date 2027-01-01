"""Regímenes y riesgo dinámico (score legado de contexto, sin alfa OOS).

Score 0-100 de contexto (mayor = clima más favorable según el modelo;
NO es señal de compra demostrada: IC ~0 fuera de muestra)
que combina, SIN look-ahead (señales en t usan solo datos <= t):
  - tendencia/momentum (SPY vs MA200, momentum 12-1)
  - extensión contrarian (drawdown desde máximo, RSI, distancia a MA50)
  - régimen HMM gaussiano de 3 estados multivariado v2 fase 4
    (log-VIX, vol21 SPY, crédito HYG/IEF, pendiente TNX-IRX, absorción
    Kritzman; ver src/regime.py), EM propio, probabilidades FILTRADAS
    (forward), nunca suavizadas; régimen y contexto se reportan por
    separado y el score 0-100 queda como legado de compatibilidad
  - estrés macro/geopolítico por proxies de mercado (VIX y su estructura
    temporal, crédito HYG/LQD, oro/SPY, petróleo, dólar, curva 10a-3m)
  - estacionalidad mensual con encogimiento (prior débil, peso pequeño)

Los pesos del score son PRIORS documentados en config.yaml, NO optimizados
en muestra. La validación walk-forward decide si aporta fuera de muestra.
Investigación educativa; no es asesoría financiera personalizada.
"""
from __future__ import annotations

import math

import numpy as np
import pandas as pd
from scipy import stats

# ---------------------------------------------------------------- HMM propio
def _logsumexp(a, axis=None):
    a = np.asarray(a, dtype=float)
    m = np.max(a, axis=axis, keepdims=True)
    m_safe = np.where(np.isfinite(m), m, 0.0)
    out = m_safe + np.log(np.sum(np.exp(a - m_safe), axis=axis, keepdims=True))
    return np.squeeze(out, axis=axis) if axis is not None else float(np.squeeze(out))


class GaussianHMM:
    """HMM gaussiano diagonal, EM en ESPACIO LOGARÍTMICO (Fase 0 v3).

    Corrección auditoría v3 §3.5: la versión escalada producía probs NaN
    ante outlier + varianza colapsada al piso absoluto 1e-6 (emisión 0 en
    todos los estados, scale=0, división por cero en gamma/xi). Ahora:
    - forward/backward/gamma/xi con logsumexp (sin scale que pueda ser 0);
    - piso de varianza RELATIVO a la varianza global de cada feature en la
      ventana de ajuste (var_floor_rel * var_global, default 1e-4), no
      absoluto: un estado no colapsa a una delta sobre un punto;
    - log-emisiones acotadas inferiormente (-1e12) y entradas no finitas
      rechazadas con error claro en fit/filtered_probs;
    - guardas Nk/A: un estado sin masa conserva mu/var previos y su fila
      de A se renormaliza (nunca NaN).
    Solo probabilidades FILTRADAS para señales (forward); el suavizado
    gamma/xi vive dentro del EM de ajuste, como antes."""

    def __init__(self, k=3, seed=0, max_iter=80, tol=1e-5,
                 var_floor_rel=1e-4):
        self.k, self.seed, self.max_iter, self.tol = k, seed, max_iter, tol
        self.var_floor_rel = float(var_floor_rel)

    @staticmethod
    def _check_X(X):
        X = np.asarray(X, dtype=float)
        if X.ndim != 2 or len(X) == 0:
            raise ValueError("HMM: X debe ser (T,D) con T>=1")
        if not np.isfinite(X).all():
            raise ValueError("HMM: X contiene NaN/inf; limpiar antes de ajustar")
        return X

    def _var_floor(self, X):
        # piso relativo por feature; suelo absoluto ínfimo solo si la
        # feature es constante en toda la ventana (var global 0)
        return np.maximum(self.var_floor_rel * X.var(axis=0), 1e-12)

    def _log_emission(self, X):
        # X: (T,D) -> (T,K) log N(x | mu_k, diag(var_k)), siempre finito
        var = np.maximum(self.var, 1e-300)
        out = np.empty((len(X), self.k))
        for k in range(self.k):
            diff = X - self.mu[k]
            out[:, k] = -0.5 * (np.sum(diff**2 / var[k], axis=1)
                                + np.sum(np.log(2 * np.pi * var[k])))
        return np.clip(out, -1e12, 1e12)

    def _log_forward(self, logB):
        T, K = logB.shape
        logA = np.log(np.clip(self.A, 1e-300, None))
        log_alpha = np.empty((T, K))
        log_alpha[0] = np.log(np.clip(self.pi, 1e-300, None)) + logB[0]
        for t in range(1, T):
            log_alpha[t] = logB[t] + _logsumexp(
                log_alpha[t - 1][:, None] + logA, axis=0)
        loglik = float(_logsumexp(log_alpha[-1]))
        return log_alpha, loglik

    def _log_backward(self, logB):
        T, K = logB.shape
        logA = np.log(np.clip(self.A, 1e-300, None))
        log_beta = np.zeros((T, K))
        for t in range(T - 2, -1, -1):
            log_beta[t] = _logsumexp(
                logA + (logB[t + 1] + log_beta[t + 1])[None, :], axis=1)
        return log_beta

    def fit(self, X, init=None):
        X = self._check_X(X)
        floor = self._var_floor(X)
        if init is not None:  # warm-start: parámetros del refit anterior
            self.mu, self.var, self.A, self.pi = (init.mu.copy(), init.var.copy(),
                                                  init.A.copy(), init.pi.copy())
            self.var = np.maximum(self.var, floor)
            return self._em(X, floor)
        T, D = X.shape
        # init determinista: terciles de |primera feature|
        order = np.argsort(np.abs(X[:, 0]))
        groups = np.array_split(order, self.k)
        self.mu = np.array([X[g].mean(axis=0) for g in groups])
        self.var = np.maximum(
            np.array([X[g].var(axis=0) for g in groups]), floor)
        self.A = np.full((self.k, self.k), 0.05 / max(self.k - 1, 1))
        np.fill_diagonal(self.A, 0.95)
        self.pi = np.full(self.k, 1.0 / self.k)
        return self._em(X, floor)

    def _em(self, X, floor):
        prev = -np.inf
        for _ in range(self.max_iter):
            logB = self._log_emission(X)
            log_alpha, ll = self._log_forward(logB)
            log_beta = self._log_backward(logB)
            log_gamma = log_alpha + log_beta
            log_gamma -= _logsumexp(log_gamma, axis=1)[:, None]
            gamma = np.exp(log_gamma)
            logA = np.log(np.clip(self.A, 1e-300, None))
            log_xi = (log_alpha[:-1][:, :, None] + logA[None]
                      + (logB[1:] + log_beta[1:])[:, None, :])
            log_xi -= _logsumexp(log_xi.reshape(len(X) - 1, -1),
                                 axis=1)[:, None, None]
            xi_sum = np.exp(log_xi).sum(axis=0) if len(X) > 1 else self.A.copy()
            self.pi = gamma[0] / max(gamma[0].sum(), 1e-300)
            row = xi_sum.sum(axis=1, keepdims=True)
            self.A = np.where(row > 1e-12, xi_sum / np.maximum(row, 1e-300),
                              self.A)
            self.A = self.A / self.A.sum(axis=1, keepdims=True)
            Nk = gamma.sum(axis=0)
            for k in range(self.k):
                if Nk[k] <= 1e-10:
                    continue  # estado sin masa: conserva mu/var (sin NaN)
                self.mu[k] = (gamma[:, k][:, None] * X).sum(axis=0) / Nk[k]
                diff = X - self.mu[k]
                self.var[k] = np.maximum(
                    (gamma[:, k][:, None] * diff**2).sum(axis=0) / Nk[k],
                    floor)
            if abs(ll - prev) < self.tol * (abs(ll) + 1):
                prev = ll
                break
            prev = ll
        self.loglik_ = prev
        return self

    def filtered_probs(self, X):
        """P(estado_t | datos <= t): solo forward, apto para señales.
        Filas suman 1 y son finitas incluso ante outliers extremos."""
        X = self._check_X(X)
        log_alpha, _ = self._log_forward(self._log_emission(X))
        log_p = log_alpha - _logsumexp(log_alpha, axis=1)[:, None]
        p = np.exp(log_p)
        return p / p.sum(axis=1, keepdims=True)


def order_states_by_vol(hmm: GaussianHMM, feat_std_ret: float):
    """Ordena estados por volatilidad del retorno SPY: calma/transición/estrés."""
    vol = np.sqrt(hmm.var[:, 0]) * feat_std_ret
    return np.argsort(vol), vol


# ------------------------------------------------------------------ señales
def _clip100(x):
    return float(np.clip(x, 0.0, 100.0))

def rsi(price: pd.Series, n=14) -> pd.Series:
    d = price.diff()
    up = d.clip(lower=0).ewm(alpha=1/n, adjust=False).mean()
    dn = (-d.clip(upper=0)).ewm(alpha=1/n, adjust=False).mean()
    return 100 - 100 / (1 + up / dn.replace(0, np.nan))

def trend_score(price: pd.Series) -> pd.Series:
    ma200 = price.rolling(200).mean()
    dist = price / ma200 - 1
    mom121 = price.shift(21) / price.shift(252) - 1
    s_ma = 50 + 50 * np.tanh(dist / 0.10)
    s_mom = 50 + 50 * np.tanh(mom121 / 0.20)
    return (s_ma + s_mom) / 2

def contrarian_score(price: pd.Series) -> pd.Series:
    dd = price / price.cummax() - 1                       # <= 0
    s_dd = (-dd / 0.30).clip(0, 1) * 100
    s_rsi = 100 - rsi(price)
    ma50 = price.rolling(50).mean()
    z = (price / ma50 - 1) / (price / ma50 - 1).rolling(252).std()
    s_z = 50 - 50 * np.tanh(z / 2)
    return (s_dd + s_rsi + s_z) / 3

def stress_score(ctx: pd.DataFrame, prices: pd.DataFrame) -> tuple[pd.Series, pd.DataFrame]:
    """100 = sin estrés. Proxies indirectos; cada subseñal documentada."""
    sub = {}
    vix = ctx["^VIX"]
    sub["vix_nivel"] = 100 - 100 * ((vix - 12) / 28).clip(0, 1)
    if "^VIX3M" in ctx:
        ratio = vix / ctx["^VIX3M"]
        sub["vix_estructura"] = (50 - 200 * (ratio - 0.95)).clip(0, 100)
    if {"HYG", "LQD"} <= set(ctx.columns):
        rel = (ctx["HYG"] / ctx["LQD"]).pct_change(63)
        sub["credito_hyg_lqd"] = 50 + 50 * np.tanh(rel / 0.03)
    gold_rel = (prices["GLD"] / prices["SPY"]).pct_change(63)
    sub["oro_vs_spy"] = 50 - 50 * np.tanh(gold_rel / 0.10)
    if "CL=F" in ctx:
        oil = ctx["CL=F"].pct_change(21)
        sub["petroleo_shock"] = 100 - 100 * (oil.abs() / 0.30).clip(0, 1)
    if "DX-Y.NYB" in ctx:
        usd = ctx["DX-Y.NYB"].pct_change(63)
        sub["dolar"] = 50 - 50 * np.tanh(usd / 0.05)
    if {"^TNX", "^IRX"} <= set(ctx.columns):
        spread = ctx["^TNX"] - ctx["^IRX"]
        sub["curva_10a_3m"] = 50 + 25 * np.tanh(spread / 1.0)
    df = pd.DataFrame(sub)
    return df.mean(axis=1, skipna=True), df

def seasonality_monthly(spy: pd.Series, shrink_k=24) -> pd.DataFrame:
    """Estadística descriptiva por mes (toda la muestra; solo descripción)."""
    m = spy.resample("ME").last().pct_change().dropna()
    rows = []
    for mo in range(1, 13):
        x = m[m.index.month == mo]
        t = x.mean() / (x.std(ddof=1) / math.sqrt(len(x))) if len(x) > 2 else np.nan
        rows.append(dict(mes=mo, n=len(x), media=x.mean(), mediana=x.median(),
                         pct_positivo=(x > 0).mean(), t_stat=t,
                         media_encogida=x.mean() * len(x) / (len(x) + shrink_k)))
    return pd.DataFrame(rows).set_index("mes")

def seasonality_score_at(spy_monthly_ret: pd.Series, t: pd.Timestamp, shrink_k=24) -> float:
    """Score del mes siguiente usando SOLO meses completos <= t, con encogimiento."""
    target = (t + pd.offsets.MonthBegin(1)).month
    hist = spy_monthly_ret[(spy_monthly_ret.index.month == target)
                           & (spy_monthly_ret.index <= t)]
    if len(hist) < 3:
        return 50.0
    shrunk = hist.mean() * len(hist) / (len(hist) + shrink_k)
    return _clip100(50 + 1500 * shrunk)

# ------------------------------------------------------------- score mensual
def compute_score_history(prices, ctx, cfg, start="2013-01-01"):
    """Score mensual walk-forward v2 fase 4.

    Régimen: HMM multivariado (log-VIX, vol21, crédito HYG/IEF,
    pendiente TNX-IRX, absorción Kritzman; fallbacks documentados en
    src/regime.py), probabilidades FILTRADAS, refit trimestral expanding.
    Salidas SEPARADAS: `regimen` (p filtradas + puntos) vs indicadores de
    `contexto` (tendencia/contrarian, y estrés/estacionalidad en sus
    columnas); el `score` legado 0-100 se conserva por compatibilidad
    (score_legado) pero ya no es la única lectura: promediar régimen con
    contexto destruye información (calma+sobreextendido != estrés+barato).
    """
    from .regime import filtered_regime_probs, regime_features
    tcfg = cfg["timing"]
    w = tcfg["weights"]
    spy = prices["SPY"].dropna()
    ctx_ff = ctx.reindex(spy.index).ffill()
    feats, dropped = regime_features(prices, ctx_ff, cfg)
    probs_df, info = filtered_regime_probs(feats, cfg, start=start)
    trend = trend_score(spy); contra = contrarian_score(spy)
    stress, stress_sub = stress_score(ctx_ff, prices)
    spy_mret = spy.resample("ME").last().pct_change().dropna()
    regime_pts = tcfg["regime_points"]
    rows = []
    for t_day, prow in probs_df.iterrows():
        probs = prow[["p_calma", "p_transicion", "p_estres"]].values
        comp = dict(
            tendencia=float(trend.loc[t_day]),
            contrarian=float(contra.loc[t_day]),
            regimen=float(np.dot(probs, regime_pts[:len(probs)])),
            estres=float(stress.loc[t_day]),
            estacionalidad=seasonality_score_at(
                spy_mret, t_day, tcfg["seasonality_shrink_k"]),
        )
        score = sum(w[k] * comp[k] for k in w)
        rows.append(dict(fecha=t_day, score=score, score_legado=score,
                         contexto=(comp["tendencia"] + comp["contrarian"]) / 2,
                         **comp, p_calma=probs[0], p_transicion=probs[1],
                         p_estres=probs[2], spy=float(spy.loc[t_day])))
    hist = pd.DataFrame(rows).set_index("fecha")
    # mu/vol SPY por estado: ponderado por p filtradas mensuales sobre
    # retornos mensuales (descriptivo, causal: solo meses <= último)
    mret = spy_mret.reindex(probs_df.index, method="ffill").dropna()
    P = probs_df.loc[mret.index].values
    mu_ann = np.array([np.average(mret.values, weights=P[:, k]) * 12
                       for k in range(P.shape[1])])
    vol_ann = np.array([math.sqrt(np.average(
        (mret.values - mu_ann[k] / 12) ** 2, weights=P[:, k])) * math.sqrt(12)
        for k in range(P.shape[1])])
    last_hmm_info = dict(mu_ann=mu_ann, vol_ann=vol_ann, A=info.get("A"),
                         probs=info.get("probs"), n_train=info.get("n_train"),
                         features=info.get("features"),
                         features_omitidas=dropped)
    return hist, last_hmm_info, stress_sub

def current_asset_scores(prices, market_comp: dict, cfg) -> pd.DataFrame:
    """Score por activo: tendencia+contrarian propios + régimen/estrés/
    estacionalidad de mercado compartidos (mismos pesos del config)."""
    w = cfg["timing"]["weights"]
    rows = []
    for t in prices.columns:
        p = prices[t].dropna()
        if len(p) < 300:
            continue
        tr, co = float(trend_score(p).iloc[-1]), float(contrarian_score(p).iloc[-1])
        score = (w["tendencia"] * tr + w["contrarian"] * co
                 + w["regimen"] * market_comp["regimen"]
                 + w["estres"] * market_comp["estres"]
                 + w["estacionalidad"] * market_comp["estacionalidad"])
        rows.append(dict(ticker=t, score=score, tendencia=tr, contrarian=co,
                         drawdown=float(p.iloc[-1] / p.max() - 1),
                         mom_12_1=float(p.iloc[-22] / p.iloc[-253] - 1) if len(p) > 253 else np.nan,
                         rsi=float(rsi(p).iloc[-1])))
    return pd.DataFrame(rows).sort_values("score", ascending=False).reset_index(drop=True)

# ---------------------------------------------------------------- validación
def _perf(daily_ret: pd.Series, rf_daily: pd.Series) -> dict:
    r = daily_ret.dropna()
    yrs = len(r) / 252
    cum = (1 + r).prod()
    vol = r.std() * math.sqrt(252)
    sharpe = (r - rf_daily.reindex(r.index)).mean() * 252 / vol if vol > 0 else np.nan
    dd = (1 + r).cumprod() / (1 + r).cumprod().cummax() - 1
    return dict(cagr=cum ** (1 / yrs) - 1, vol=vol, sharpe=sharpe,
                maxdd=float(dd.min()), retorno_total=cum - 1)

def validate_rules(prices, ctx, hist: pd.DataFrame, cfg) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Reglas mensuales sobre SPY vs buy&hold y DCA, costos 10 bps.
    Exposición fijada en fin de mes t rige el mes t+1 (sin look-ahead)."""
    cost = (cfg["transaction_cost_bps"] + cfg["slippage_bps"]) / 1e4
    spy = prices["SPY"].dropna()
    ret = spy.pct_change()
    rf_d = (ctx["^IRX"].reindex(spy.index).ffill() / 100 / 252).fillna(0.04 / 252)
    ma200 = spy.rolling(200).mean()
    # peso objetivo por mes (índice = fin de mes de decisión)
    w_rules = pd.DataFrame(index=hist.index)
    w_rules["buy_hold"] = 1.0
    w_rules["escala_score"] = 0.5 + 0.5 * hist["score"] / 100
    w_rules["binaria_score"] = np.where(hist["score"] >= 55, 1.0, 0.5)
    w_rules["tendencia_200ma"] = [1.0 if spy.loc[t] > ma200.loc[t] else 0.0
                                  for t in hist.index]
    start = hist.index[0]
    days = ret.index[(ret.index > start)]
    curves, rows = {}, []
    for rule in w_rules.columns:
        w_daily = w_rules[rule].reindex(days, method="ffill").shift(1).fillna(1.0)
        # el peso decidido en t aplica desde el día siguiente: shift sobre días
        w_prev = w_daily.shift(1).fillna(w_daily.iloc[0])
        turn = (w_daily - w_prev).abs()
        r = w_daily * ret.reindex(days) + (1 - w_daily) * rf_d.reindex(days) - turn * cost
        curves[rule] = (1 + r).cumprod()
        m = _perf(r, rf_d)
        m.update(regla=rule, rotacion_mensual=float(turn.groupby(
            [turn.index.year, turn.index.month]).sum().mean()),
            pct_invertido=float(w_daily.mean()))
        rows.append(m)
    # DCA: aportación mensual fija vs escalada por score (mismo mes de decisión)
    mret = spy.resample("ME").last().pct_change()
    for name, contrib in [("dca_fijo", pd.Series(1000.0, index=hist.index)),
                          ("dca_score", 500 + 1000 * hist["score"] / 100)]:
        val, paid = 0.0, 0.0
        for t in hist.index[:-1]:
            val += contrib.loc[t]; paid += contrib.loc[t]
            nxt = mret.index[mret.index > t][0]
            val *= (1 + mret.loc[nxt] - cost)
        rows.append(dict(regla=name, cagr=np.nan, vol=np.nan, sharpe=np.nan,
                         maxdd=np.nan, retorno_total=val / paid - 1,
                         rotacion_mensual=np.nan, pct_invertido=np.nan,
                         aportado=paid, valor_final=val))
    return pd.DataFrame(rows).set_index("regla"), pd.DataFrame(curves)

def quintile_forward(prices, hist: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Retornos forward de SPY por quintil de score. Etiquetas solapadas en
    3/6m: IC descriptivo, t-stats inflados (ver limitantes)."""
    spy_m = prices["SPY"].resample("ME").last()
    fwd = pd.DataFrame(index=hist.index)
    for h in (1, 3, 6):
        fwd[f"fwd_{h}m"] = [spy_m.asof(t + pd.offsets.MonthEnd(h)) / spy_m.asof(t) - 1
                            if t + pd.offsets.MonthEnd(h) <= spy_m.index[-1] else np.nan
                            for t in hist.index]
    q = pd.qcut(hist["score"], 5, labels=["Q1 bajo", "Q2", "Q3", "Q4", "Q5 alto"])
    tab = fwd.groupby(q, observed=True).agg(["mean", "count"])
    ic = {f"fwd_{h}m": float(stats.spearmanr(hist["score"], fwd[f"fwd_{h}m"],
                                             nan_policy="omit").statistic)
          for h in (1, 3, 6)}
    return tab, ic
