"""Régimen HMM multivariado + Sigma por régimen + vol targeting (v2 fase 4).

Features causales (solo datos <= t en cada fecha):
  log-VIX, vol realizada 21d SPY, momentum 63d del ratio de crédito
  HYG/IEF (fallback HYG/LQD; si falta, se omite y se documenta),
  pendiente TNX-IRX, absorption ratio de Kritzman (fracción de varianza
  de la correlación rodante explicada por los top-k eigenvalores,
  ventana trailing). Estandarización con media/std del TRAIN expanding
  en cada refit (pasado solamente); entre refits se reusa la del ajuste.

Probabilidades siempre FILTRADAS (forward), nunca suavizadas. El refit
es trimestral anclado al inicio de la serie: truncar el futuro no cambia
las probabilidades pasadas (test de truncamiento en smoke_timing).

Sigma por régimen: Sigma_t = sum_k p_k(t) Sigma_k, con Sigma_k la
covarianza ponderada de la ventana de entrenamiento por las p filtradas
históricas p_tau,k (tau <= t), encogida hacia la Sigma base
(regime.sigma_shrink) por el bajo n efectivo del estado de estrés.

Vol targeting: s = min(1, sigma_target / sigma_p_hat); w = s*w_base +
(1-s)*e_SHY. Es un overlay de riesgo: puede superar el tope por activo
de SHY en estrés (documentado; la alternativa sería no desriesgar).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from .timing import GaussianHMM

TD = 252


def absorption_ratio_at(returns: pd.DataFrame, dates, window: int = 252,
                        k_frac: float = 0.2) -> pd.Series:
    """Absorption ratio en cada fecha de `dates` con ventana trailing
    (obs <= fecha). k = max(1, round(k_frac*N)) eigenvalores top de la
    correlación; ratio = suma top-k / traza (=N)."""
    rets = returns.dropna(how="any")
    n = rets.shape[1]
    k = max(1, int(round(k_frac * n)))
    out = {}
    for d in dates:
        seg = rets.loc[:d].tail(window)
        if len(seg) < max(60, window // 2):
            continue
        corr = np.corrcoef(seg.values, rowvar=False)
        vals = np.linalg.eigvalsh((corr + corr.T) / 2)
        vals = np.clip(vals, 0, None)
        out[pd.Timestamp(d)] = float(np.sort(vals)[::-1][:k].sum() / vals.sum())
    return pd.Series(out).sort_index()


def regime_features(prices: pd.DataFrame, ctx: pd.DataFrame, cfg: dict,
                    panel_returns: pd.DataFrame | None = None,
                    dates=None) -> tuple[pd.DataFrame, list[str]]:
    """Features diarias de régimen + lista de omitidas (fallback).

    prices: panel con SPY (y HYG/IEF si están); ctx: ^VIX/^TNX/^IRX y
    series extra (HYG/LQD). dates: fechas donde evaluar absorción
    (default: fines de mes); el resto de features es diario causal."""
    rcfg = cfg.get("regime", {}) or {}
    dropped: list[str] = []
    spy = prices["SPY"].dropna()
    idx = spy.index
    feats: dict[str, pd.Series] = {}
    # log-VIX (fallback: solo vol realizada)
    vix = ctx["^VIX"].reindex(idx).ffill() if "^VIX" in ctx else None
    if vix is not None and vix.notna().sum() > 252:
        feats["logvix"] = np.log(vix.clip(lower=1.0))
    else:
        dropped.append("logvix (sin ^VIX usable)")
    ret = spy.pct_change()
    feats["vol21"] = ret.rolling(21).std() * np.sqrt(TD)
    # crédito HYG/IEF momentum 63d (fallback HYG/LQD, luego omitir)
    def _serie(t):
        if t in prices:
            return prices[t].reindex(idx).ffill()
        if t in ctx:
            return ctx[t].reindex(idx).ffill()
        return None
    hyg, ief, lqd = _serie("HYG"), _serie("IEF"), _serie("LQD")
    if hyg is not None and ief is not None:
        feats["credito_hyg_ief_mom63"] = (hyg / ief).pct_change(63)
    elif hyg is not None and lqd is not None:
        feats["credito_hyg_lqd_mom63"] = (hyg / lqd).pct_change(63)
        dropped.append("credito HYG/IEF -> fallback HYG/LQD")
    else:
        dropped.append("credito (sin HYG/IEF ni HYG/LQD)")
    # pendiente TNX-IRX
    if {"^TNX", "^IRX"} <= set(ctx.columns):
        feats["pendiente_tnx_irx"] = (ctx["^TNX"] - ctx["^IRX"]).reindex(idx).ffill()
    else:
        dropped.append("pendiente_tnx_irx (sin ^TNX/^IRX)")
    df = pd.DataFrame(feats).dropna()
    # absorción: cara de calcular diaria; se evalúa en `dates` y se
    # propaga hacia adelante (valor en t usa ventana <= t: causal)
    panel = panel_returns
    if panel is None:
        panel = prices.pct_change()
    if dates is None:
        dates = df.resample("ME").last().index
    ar = absorption_ratio_at(panel, dates,
                             window=int(rcfg.get("absorption_window", 252)),
                             k_frac=float(rcfg.get("absorption_k_frac", 0.2)))
    if len(ar) > 24:
        df["absorcion"] = ar.reindex(df.index, method="ffill")
        df = df.dropna()
    else:
        dropped.append("absorcion (historia insuficiente)")
    return df, dropped


def filtered_regime_probs(feats: pd.DataFrame, cfg: dict,
                          start: str | None = None) -> tuple[pd.DataFrame, dict]:
    """Probabilidades filtradas en fines de mes, refit trimestral expanding
    anclado al inicio (invariante a truncamiento futuro).

    Devuelve (probs DataFrame p_calma/p_transicion/p_estres indexado por
    último día hábil del mes, info del último ajuste). Estados ordenados
    por media de vol21 (calma -> estrés); si no hay vol21, por logvix."""
    tcfg = cfg.get("timing", {}) or {}
    rcfg = cfg.get("regime", {}) or {}
    k_states = int(tcfg.get("hmm_states", 3))
    refit = int(rcfg.get("refit_months", 3))
    month_ends = feats.resample("ME").last().index
    if start:
        month_ends = [d for d in month_ends if d >= pd.Timestamp(start)]
    vol_col = feats.columns.get_loc("vol21") if "vol21" in feats else 0
    rows, hmm, fit_i, fit_mu, fit_sd, info = [], None, -10**9, None, None, {}
    for i, t in enumerate(month_ends):
        t_day = feats.index[feats.index <= t]
        if not len(t_day):
            continue
        t_day = t_day[-1]
        train = feats.loc[:t_day]
        if len(train) < 504:  # mínimo 2 años para ajustar el HMM
            continue
        if hmm is None or i - fit_i >= refit:
            fit_mu, fit_sd = train.mean(), train.std().replace(0, 1.0)
            X_fit = ((train - fit_mu) / fit_sd).values
            hmm = GaussianHMM(k=k_states, seed=cfg["seed"],
                              var_floor_rel=float(tcfg.get(
                                  "hmm_var_floor_rel", 1e-4))).fit(
                                  X_fit, init=hmm)
            fit_i = i
        X = ((train - fit_mu) / fit_sd).values
        order = np.argsort(hmm.mu[:, vol_col])
        probs = hmm.filtered_probs(X)[-1][order]
        rows.append(dict(fecha=t_day, p_calma=probs[0],
                         p_transicion=probs[1] if len(probs) > 2 else 0.0,
                         p_estres=probs[-1]))
        info = dict(mu=hmm.mu[order], var=hmm.var[order],
                    A=hmm.A[np.ix_(order, order)], probs=probs,
                    features=list(feats.columns), n_train=len(train),
                    fit_mu=fit_mu, fit_sd=fit_sd, hmm=hmm, order=order)
    probs_df = pd.DataFrame(rows).set_index("fecha") if rows else pd.DataFrame(
        columns=["p_calma", "p_transicion", "p_estres"])
    return probs_df, info


def probs_at(probs: pd.DataFrame, date: pd.Timestamp) -> np.ndarray | None:
    """Probabilidad filtrada vigente ANTES de `date` (último fin de mes
    estrictamente anterior: sin look-ahead en el rebalanceo)."""
    past = probs[probs.index < date]
    if not len(past):
        return None
    return past.iloc[-1].values.astype(float)


def regime_covariance(train: pd.DataFrame, probs: pd.DataFrame,
                      p_now: np.ndarray, base_cov: pd.DataFrame,
                      cfg: dict) -> pd.DataFrame:
    """Sigma_t = sum_k p_k Sigma_k; Sigma_k ponderada por p_tau,k con
    tau en la ventana (p de último fin de mes <= tau, filtrada en tau),
    encogida hacia base_cov con regime.sigma_shrink (default 0.5)."""
    shrink = float((cfg.get("regime", {}) or {}).get("sigma_shrink", 0.5))
    # p histórica vigente en cada día de train (ffill desde fin de mes)
    p_hist = probs.reindex(train.index, method="ffill")
    # días sin prob previa (inicio) reciben la primera disponible solo si
    # es <= ese día; reindex ffill ya garantiza eso, NaN inicial se excluye
    ok = p_hist.notna().all(axis=1)
    X = train.values.astype(float)
    mu_d = X.mean(axis=0)
    Xc = X - mu_d
    S_base = base_cov.values.astype(float)
    S_t = np.zeros_like(S_base)
    for k in range(len(p_now)):
        w = np.where(ok.values, p_hist.values[:, k], 0.0)
        if w.sum() <= 1e-9:
            S_k = S_base
        else:
            wn = w / w.sum()
            S_k = (Xc * wn[:, None]).T @ Xc * TD
            S_k = (1 - shrink) * S_k + shrink * S_base
        S_t += p_now[k] * S_k
    S_t = (S_t + S_t.T) / 2
    return pd.DataFrame(S_t, index=base_cov.index, columns=base_cov.columns)


def vol_target_weights(w: np.ndarray, cov: pd.DataFrame, tickers,
                       cfg: dict, safe: str = "SHY") -> tuple[np.ndarray, float]:
    """s=min(1, sigma_target/sigma_p_hat); resto a SHY. Devuelve (w, s)."""
    target = float(cfg["constraints"].get("sigma_target", 0.10))
    sigma_p = float(np.sqrt(max(w @ cov.values @ w, 0.0)))
    s = min(1.0, target / sigma_p) if sigma_p > 0 else 1.0
    out = s * np.asarray(w, dtype=float)
    if safe in tickers:
        out[tickers.index(safe)] += 1 - s
    else:  # sin activo seguro en el universo: no se aplica (documentado)
        return np.asarray(w, dtype=float), 1.0
    return out, s
