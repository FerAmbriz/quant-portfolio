"""Oportunidad de compra sobre el tiempo (market timing / entry score).

Score 0-100 (mayor = mejor momento de entrada a 3-6 meses según el modelo)
que combina, SIN look-ahead (señales en t usan solo datos <= t):
  - tendencia/momentum (SPY vs MA200, momentum 12-1)
  - extensión contrarian (drawdown desde máximo, RSI, distancia a MA50)
  - régimen HMM gaussiano de 3 estados (features: log-VIX y volatilidad
    realizada de 21 días del SPY),
    EM propio, probabilidades FILTRADAS (forward), nunca suavizadas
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
class GaussianHMM:
    """HMM gaussiano diagonal, EM con forward-backward escalado (K estados)."""

    def __init__(self, k=3, seed=0, max_iter=80, tol=1e-5):
        self.k, self.seed, self.max_iter, self.tol = k, seed, max_iter, tol

    def _log_emission(self, X):
        # X: (T,D) -> (T,K) log N(x | mu_k, diag(var_k))
        T, D = X.shape
        out = np.empty((T, self.k))
        for k in range(self.k):
            diff = X - self.mu[k]
            out[:, k] = -0.5 * (np.sum(diff**2 / self.var[k], axis=1)
                                + np.sum(np.log(2 * np.pi * self.var[k])))
        return out

    def _forward(self, logB):
        T, K = logB.shape
        B = np.exp(logB - logB.max(axis=1, keepdims=True))
        alpha = np.empty((T, K)); scale = np.empty(T)
        alpha[0] = self.pi * B[0]; scale[0] = alpha[0].sum(); alpha[0] /= scale[0]
        for t in range(1, T):
            alpha[t] = (alpha[t-1] @ self.A) * B[t]
            scale[t] = alpha[t].sum(); alpha[t] /= scale[t]
        loglik = float(np.sum(np.log(scale) + logB.max(axis=1)))
        return alpha, scale, B, loglik

    def _backward(self, B, scale):
        T, K = B.shape
        beta = np.empty((T, K)); beta[-1] = 1.0
        for t in range(T - 2, -1, -1):
            beta[t] = (self.A @ (B[t+1] * beta[t+1])) / scale[t+1]
        return beta

    def fit(self, X, init=None):
        if init is not None:  # warm-start: parámetros del refit anterior
            self.mu, self.var, self.A, self.pi = (init.mu.copy(), init.var.copy(),
                                                  init.A.copy(), init.pi.copy())
            return self._em(X)
        rng = np.random.default_rng(self.seed)
        T, D = X.shape
        # init determinista: terciles de |retorno| (volatilidad) de la 1a feature
        order = np.argsort(np.abs(X[:, 0]))
        groups = np.array_split(order, self.k)
        self.mu = np.array([X[g].mean(axis=0) for g in groups])
        self.var = np.array([X[g].var(axis=0) + 1e-4 for g in groups])
        self.A = np.full((self.k, self.k), 0.05 / max(self.k - 1, 1))
        np.fill_diagonal(self.A, 0.95)
        self.pi = np.full(self.k, 1.0 / self.k)
        return self._em(X)

    def _em(self, X):
        prev = -np.inf
        for _ in range(self.max_iter):
            logB = self._log_emission(X)
            alpha, scale, B, ll = self._forward(logB)
            beta = self._backward(B, scale)
            gamma = alpha * beta; gamma /= gamma.sum(axis=1, keepdims=True)
            m = (alpha[:-1][:, :, None] * self.A[None]) * (B[1:] * beta[1:])[:, None, :]
            xi_sum = (m / m.sum(axis=(1, 2), keepdims=True)).sum(axis=0)
            self.pi = gamma[0]
            self.A = xi_sum / xi_sum.sum(axis=1, keepdims=True)
            Nk = gamma.sum(axis=0)
            self.mu = (gamma.T @ X) / Nk[:, None]
            for k in range(self.k):
                diff = X - self.mu[k]
                self.var[k] = (gamma[:, k][:, None] * diff**2).sum(axis=0) / Nk[k] + 1e-6
            if abs(ll - prev) < self.tol * (abs(ll) + 1):
                break
            prev = ll
        self.loglik_ = prev
        return self

    def filtered_probs(self, X):
        """P(estado_t | datos <= t): solo forward, apto para señales."""
        alpha, _, _, _ = self._forward(self._log_emission(X))
        return alpha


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
    """Score mensual walk-forward: HMM reentrenado (expanding) cada mes,
    probabilidades filtradas; resto de señales con datos <= fin de mes."""
    tcfg = cfg["timing"]
    w = tcfg["weights"]
    spy = prices["SPY"].dropna()
    ret = spy.pct_change()
    vix = ctx["^VIX"].reindex(spy.index).ffill()
    # features de RÉGIMEN = volatilidad (log VIX + vol realizada 21d);
    # con retorno crudo los estados se parten por signo, no por régimen
    feats = pd.DataFrame({"logvix": np.log(vix),
                          "vol21": ret.rolling(21).std() * np.sqrt(252)}).dropna()
    trend = trend_score(spy); contra = contrarian_score(spy)
    stress, stress_sub = stress_score(ctx.reindex(spy.index).ffill(), prices)
    spy_mret = spy.resample("ME").last().pct_change().dropna()
    month_ends = spy.resample("ME").last().index
    month_ends = [d for d in month_ends if d >= pd.Timestamp(start)]
    regime_pts = tcfg["regime_points"]  # [calma, transicion, estres]
    rows, last_hmm_info, hmm, hmm_fit_idx, fit_mu, fit_sd = [], None, None, -99, None, None
    for i, t in enumerate(month_ends):
        t_day = spy.index[spy.index <= t][-1]
        train = feats.loc[:t_day]
        if hmm is None or i - hmm_fit_idx >= 3:  # refit trimestral, expanding
            fit_mu, fit_sd = train.mean(), train.std()
            X_fit = ((train - fit_mu) / fit_sd).values
            hmm = GaussianHMM(k=tcfg["hmm_states"], seed=cfg["seed"]).fit(X_fit, init=hmm)
            hmm_fit_idx = i
        mu_f, sd_f = fit_mu, fit_sd  # misma estandarización del ajuste
        X = ((train - mu_f) / sd_f).values
        order = np.argsort(hmm.mu[:, 1])  # por vol realizada: calma->estrés
        probs_all = hmm.filtered_probs(X)[:, order]
        probs = probs_all[-1]             # filtrada en t
        # μ/vol del retorno SPY por estado (ponderado por prob. filtrada)
        r_train = ret.reindex(train.index).fillna(0).values
        mu_ret = np.array([np.average(r_train, weights=probs_all[:, k]) * 252
                           for k in range(len(order))])
        vol_ann = np.array([math.sqrt(np.average(
            (r_train - mu_ret[k] / 252) ** 2, weights=probs_all[:, k])) * math.sqrt(252)
            for k in range(len(order))])
        comp = dict(
            tendencia=float(trend.loc[t_day]),
            contrarian=float(contra.loc[t_day]),
            regimen=float(np.dot(probs, regime_pts[:len(probs)])),
            estres=float(stress.loc[t_day]),
            estacionalidad=seasonality_score_at(spy_mret, t_day, tcfg["seasonality_shrink_k"]),
        )
        score = sum(w[k] * comp[k] for k in w)
        rows.append(dict(fecha=t_day, score=score, **comp,
                         p_calma=probs[0], p_transicion=probs[1] if len(probs) > 1 else 0.0,
                         p_estres=probs[-1], spy=float(spy.loc[t_day])))
        last_hmm_info = dict(mu_ann=mu_ret, vol_ann=vol_ann,
                             A=hmm.A[np.ix_(order, order)], probs=probs,
                             n_train=len(train))
    hist = pd.DataFrame(rows).set_index("fecha")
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
