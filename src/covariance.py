"""Estimación de mu y Sigma (v1 + v2 fase 2).

v1 (default hasta que la ablación diga otra cosa): mu = media histórica
encogida 70% hacia ancla 8% + tilt momentum 12-1, clip [-2%, 16%];
Sigma = Ledoit-Wolf.

v2 fase 2 (opciones seleccionables en config estimation.*):
- Priors por clase: mu_prior = rf + prima de clase (equity 5pp, bonds 1pp,
  long_bonds 1.5pp, gold_commod 0.5pp).
- Black-Litterman: Pi = delta * Sigma * w_ref (w_ref equal / por clase /
  risk parity), views absolutas de momentum 12-1 P/Q con
  Omega = diag(tau * P Sigma P'), posterior cerrado. Sin views, mu = Pi.
- Compresión tanh suave en vez del clip duro de 16%: monótona, preserva
  orden, asíntotas centro ± escala.
- Denoising Marchenko-Pastur de la correlación (lambda+ , reemplazo por
  media de eigenvalores ruidosos: preserva traza, PSD).
- Híbrido diagonal EWMA o GARCH(1,1) + correlación denoised.
- Descomposición factorial PCA diagnóstica Sigma = B Sigma_f B' + D.

Todo causal: solo se usa la ventana de entrenamiento recibida y rf
conocido antes del rebalanceo (lo garantiza backtest.walk_forward).
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.optimize import minimize
from sklearn.covariance import LedoitWolf

TD = 252


# --- mu v1 ----------------------------------------------------------------

def expected_returns(returns: pd.DataFrame, shrink: float = 0.7,
                     momentum_weight: float = 0.02) -> pd.Series:
    """Media anualizada encogida 70% hacia un ancla de 8% nominal de largo plazo + tilt de
    momentum 12-1 (z-score * 2 pp, acotado a ±4 pp). Estimador deliberadamente
    conservador: la media histórica cruda es el insumo más ruidoso de Markowitz."""
    mu_hist = returns.mean() * TD
    # ancla de largo plazo 8% nominal: encoger solo hacia la media del
    # universo no corrige un quinquenio alcista completo
    mu = (1 - shrink) * mu_hist + shrink * 0.08
    if len(returns) > TD:
        mom = (1 + returns.iloc[-TD:-21]).prod() - 1  # 12-1 meses
        z = (mom - mom.mean()) / (mom.std() or 1)
        mu = mu + (z * momentum_weight).clip(-0.04, 0.04)
    # techo/piso prudentes: medias históricas de 5 años alcistas no son pronóstico
    return mu.clip(-0.02, 0.16)


def momentum_12_1(returns: pd.DataFrame) -> pd.Series:
    """Retorno acumulado 12-1 meses (sin el último mes) por activo."""
    if len(returns) <= TD:
        return pd.Series(0.0, index=returns.columns)
    return (1 + returns.iloc[-TD:-21]).prod() - 1


# --- priors por clase y compresión tanh (v2) -------------------------------

def asset_class_of(ticker: str, cfg: dict) -> str:
    for cls, members in (cfg.get("asset_classes", {}) or {}).items():
        if ticker in members:
            return cls
    return "equity"  # default documentado: prima de equity


def class_priors(tickers, cfg: dict, rf: float) -> pd.Series:
    """mu_prior = rf + prima por clase de activo (config estimation.
    priors_premium). Priors fijados a priori, no ajustados en muestra."""
    primas = (cfg.get("estimation", {}) or {}).get(
        "priors_premium",
        {"equity": 0.05, "bonds": 0.01, "long_bonds": 0.015,
         "gold_commod": 0.005})
    return pd.Series({t: rf + float(primas[asset_class_of(t, cfg)])
                      for t in tickers})


def soft_compress(mu: pd.Series, center, scale: float = 0.08) -> pd.Series:
    """Compresión tanh: centro + escala*tanh((mu-centro)/escala).

    Sustituye al clip duro [-2%,16%] de v1: es suave, estrictamente
    monótona (preserva el orden entre activos) y acota a centro±escala
    sin apilar masa en el borde. Con centro=prior por activo, ningún mu
    se aleja del prior más de `scale`."""
    c = center if isinstance(center, pd.Series) else pd.Series(center, index=mu.index)
    return c + scale * np.tanh((mu - c) / scale)


def _compress(mu: pd.Series, cfg: dict, center) -> pd.Series:
    comp = (cfg.get("estimation", {}) or {}).get("compression", {}) or {}
    if comp.get("method", "tanh") == "tanh":
        return soft_compress(mu, center, float(comp.get("scale", 0.08)))
    lo, hi = comp.get("clip", [-0.02, 0.16])
    return mu.clip(lo, hi)


# --- Black-Litterman (v2) ---------------------------------------------------

def reference_weights(tickers, cov: pd.DataFrame, cfg: dict) -> pd.Series:
    """Pesos de referencia w_ref para Pi = delta Sigma w_ref.

    estimation.bl.reference: 'equal' (1/N), 'class' (pesos por clase de
    config repartidos igual dentro de la clase, renormalizados a las
    clases presentes) o 'risk_parity' (paridad de riesgo sobre Sigma)."""
    bl = (cfg.get("estimation", {}) or {}).get("bl", {}) or {}
    ref = bl.get("reference", "equal")
    n = len(tickers)
    if ref == "equal":
        return pd.Series(np.full(n, 1 / n), index=tickers)
    if ref == "class":
        pesos_clase = bl.get("class_weights",
                             {"equity": 0.60, "bonds": 0.25,
                              "long_bonds": 0.05, "gold_commod": 0.10})
        clases = [asset_class_of(t, cfg) for t in tickers]
        presentes = {c: float(pesos_clase.get(c, 0.0)) for c in set(clases)}
        total = sum(presentes.values()) or 1.0
        w = np.array([presentes[c] / total / clases.count(c) for c in clases])
        return pd.Series(w / w.sum(), index=tickers)
    if ref == "risk_parity":
        from .optimize import risk_parity  # sin ciclo: optimize no importa covariance
        mu0 = pd.Series(np.zeros(n), index=tickers)
        return pd.Series(risk_parity(mu0, cov, list(tickers), cfg), index=tickers)
    raise ValueError(f"estimation.bl.reference desconocido: {ref!r}")


def black_litterman(cov: pd.DataFrame, cfg: dict, views=None,
                    w_ref: pd.Series | None = None) -> dict:
    """Posterior Black-Litterman.

    Pi = delta * Sigma * w_ref. Views (P, Q): Omega = diag(tau * P Sigma P')
    si no se pasa Omega. Posterior:
      mu = [(tau Sigma)^-1 + P' Omega^-1 P]^-1
           [(tau Sigma)^-1 Pi + P' Omega^-1 Q]
    Sin views devuelve exactamente Pi. Devuelve dict con mu, pi, w_ref y
    cov_posterior = Sigma + M (incertidumbre de mu)."""
    bl = (cfg.get("estimation", {}) or {}).get("bl", {}) or {}
    delta = float(bl.get("delta", 2.5))
    tau = float(bl.get("tau", 0.05))
    tickers = list(cov.columns)
    S = cov.values
    if w_ref is None:
        w_ref = reference_weights(tickers, cov, cfg)
    pi = delta * S @ w_ref.values
    if views is None:
        return {"mu": pd.Series(pi, index=tickers),
                "pi": pd.Series(pi, index=tickers), "w_ref": w_ref,
                "cov_posterior": cov.copy()}
    P, Q = views[0], np.asarray(views[1], dtype=float)
    P = np.atleast_2d(np.asarray(P, dtype=float))
    omega = (np.diag(tau * np.diag(P @ S @ P.T)) if len(views) < 3
             else np.asarray(views[2], dtype=float))
    tauS_inv = np.linalg.inv(tau * S)
    omega_inv = np.linalg.inv(omega)
    M_inv = tauS_inv + P.T @ omega_inv @ P
    M = np.linalg.inv(M_inv)
    mu = M @ (tauS_inv @ pi + P.T @ omega_inv @ Q)
    return {"mu": pd.Series(mu, index=tickers),
            "pi": pd.Series(pi, index=tickers), "w_ref": w_ref,
            "cov_posterior": pd.DataFrame(S + M, index=tickers, columns=tickers)}


def momentum_views(returns: pd.DataFrame, pi: pd.Series, cfg: dict):
    """Views absolutas de momentum 12-1: P = I, Q = Pi + tilt, con
    tilt = clip(z_momentum * view_scale, ±view_clip) — misma magnitud
    documentada que el tilt v1 (2pp por sigma, ±4pp), pero ahora pasa
    por el posterior BL con Omega = diag(tau Sigma) en vez de sumarse
    directo a mu."""
    bl = (cfg.get("estimation", {}) or {}).get("bl", {}) or {}
    mom = momentum_12_1(returns)
    z = (mom - mom.mean()) / (mom.std() or 1)
    tilt = (z * float(bl.get("view_scale", 0.02))).clip(
        -float(bl.get("view_clip", 0.04)), float(bl.get("view_clip", 0.04)))
    P = np.eye(len(pi))
    Q = (pi + tilt).values
    return P, Q


def estimate_mu(returns: pd.DataFrame, cfg: dict, rf: float,
                cov: pd.DataFrame | None = None,
                method: str | None = None) -> pd.Series:
    """Despacha el estimador de mu según estimation.mu_method.

    - anchor8 (v1, default): expected_returns tal cual.
    - class_priors: prior por clase + tilt momentum, compresión tanh
      centrada en el prior.
    - black_litterman: Pi con w_ref de config + views momentum sobre la
      Sigma elegida, compresión tanh centrada en Pi."""
    est = cfg.get("estimation", {}) or {}
    method = method or est.get("mu_method", "anchor8")
    tickers = list(returns.columns)
    if method == "anchor8":
        return expected_returns(
            returns, shrink=float(est.get("anchor_shrink", 0.7)),
            momentum_weight=float(est.get("momentum_weight", 0.02)))
    if method == "class_priors":
        prior = class_priors(tickers, cfg, rf)
        mom = momentum_12_1(returns)
        z = (mom - mom.mean()) / (mom.std() or 1)
        mu = prior + (z * float(est.get("momentum_weight", 0.02))).clip(-0.04, 0.04)
        return _compress(mu, cfg, prior)
    if method == "black_litterman":
        if cov is None:
            cov = estimate_cov(returns, cfg)
        bl = est.get("bl", {}) or {}
        # Pi primero (sin views) para construir Q = Pi + tilt
        previo = black_litterman(cov, cfg)
        views = momentum_views(returns, previo["pi"], cfg) \
            if bl.get("views", "momentum") == "momentum" else None
        post = black_litterman(cov, cfg, views=views, w_ref=previo["w_ref"])
        return _compress(post["mu"], cfg, post["pi"])
    raise ValueError(f"estimation.mu_method desconocido: {method!r}")


# --- Sigma: LW / MP denoising / híbridos EWMA-GARCH (v2) -------------------

def covariance_matrices(returns: pd.DataFrame) -> dict[str, pd.DataFrame]:
    cols = returns.columns
    sample = returns.cov() * TD
    lw = pd.DataFrame(LedoitWolf().fit(returns.values).covariance_ * TD,
                      index=cols, columns=cols)
    ewma = returns.ewm(halflife=60).cov().xs(returns.index[-1]) * TD
    ewma = ewma.reindex(index=cols, columns=cols)
    return {"muestral": sample, "ledoit_wolf": lw, "ewma": ewma}


def mp_denoise_corr(corr: pd.DataFrame, t_obs: int) -> pd.DataFrame:
    """Denoising Marchenko-Pastur (López de Prado): eigenvalores de la
    correlación bajo lambda+ = (1+sqrt(N/T))^2 se reemplazan por su media
    (preserva la traza exactamente antes de reescalar la diagonal a 1;
    el reescalado es una congruencia diagonal positiva, mantiene PSD)."""
    C = corr.values
    n = C.shape[0]
    q = n / max(t_obs, 1)
    lambda_plus = (1 + np.sqrt(q)) ** 2
    vals, vecs = np.linalg.eigh(C)
    ruido = vals <= lambda_plus
    if ruido.any() and not ruido.all():
        vals = vals.copy()
        vals[ruido] = vals[ruido].mean()  # misma suma: traza preservada
    C_den = vecs @ np.diag(vals) @ vecs.T
    d = np.sqrt(np.clip(np.diag(C_den), 1e-16, None))
    C_den = C_den / np.outer(d, d)
    np.fill_diagonal(C_den, 1.0)
    return pd.DataFrame((C_den + C_den.T) / 2, index=corr.index,
                        columns=corr.columns)


def mp_denoised_cov(returns: pd.DataFrame) -> pd.DataFrame:
    """Sigma = D C_denoised D con vols muestrales de la ventana."""
    vols = returns.std() * np.sqrt(TD)
    corr_den = mp_denoise_corr(returns.corr(), len(returns))
    S = corr_den.values * np.outer(vols.values, vols.values)
    return pd.DataFrame(S, index=returns.columns, columns=returns.columns)


def ewma_vols(returns: pd.DataFrame, halflife: int = 60) -> pd.Series:
    """Vol anualizada EWMA (último valor de la ventana, causal)."""
    var = returns.ewm(halflife=halflife).var().iloc[-1]
    return np.sqrt(var * TD)


def garch_vols(returns: pd.DataFrame) -> pd.Series:
    """Vol anualizada GARCH(1,1) por activo (MLE gaussiano, pronóstico a
    1 día). Si la optimización falla o alpha+beta>=1, cae a EWMA para
    ese activo (documentado; no se inventa un número)."""
    fallback = ewma_vols(returns)
    out = {}
    for t in returns.columns:
        r = returns[t].dropna().values
        r = r - r.mean()
        var0 = r.var()
        def nll(p):
            omega, alpha, beta = p
            if omega <= 0 or alpha < 0 or beta < 0 or alpha + beta >= 0.999:
                return 1e10
            sig2 = np.empty(len(r))
            sig2[0] = var0
            for i in range(1, len(r)):
                sig2[i] = omega + alpha * r[i - 1] ** 2 + beta * sig2[i - 1]
            return 0.5 * np.sum(np.log(sig2) + r ** 2 / sig2)
        try:
            res = minimize(nll, [var0 * 0.05, 0.08, 0.87], method="Nelder-Mead",
                           options={"maxiter": 400, "xatol": 1e-8, "fatol": 1e-6})
            omega, alpha, beta = res.x
            if not res.success or alpha + beta >= 0.999 or omega <= 0:
                raise RuntimeError("GARCH no convergió")
            sig2_next = omega + alpha * r[-1] ** 2 + beta * var0
            out[t] = float(np.sqrt(sig2_next * TD))
        except Exception:  # noqa: BLE001 - fallback documentado
            out[t] = float(fallback[t])
    return pd.Series(out)


def hybrid_cov(returns: pd.DataFrame, vols: pd.Series) -> pd.DataFrame:
    """Sigma híbrida: diagonal de vols (EWMA/GARCH) + correlación
    denoised MP de la ventana."""
    corr_den = mp_denoise_corr(returns.corr(), len(returns))
    v = vols.reindex(returns.columns).values
    S = corr_den.values * np.outer(v, v)
    return pd.DataFrame(S, index=returns.columns, columns=returns.columns)


def estimate_cov(returns: pd.DataFrame, cfg: dict,
                 method: str | None = None) -> pd.DataFrame:
    """Despacha el estimador de Sigma según estimation.cov_method:
    ledoit_wolf (v1 default) | mp_denoised | ewma_denoised |
    garch_denoised | muestral | ewma."""
    est = cfg.get("estimation", {}) or {}
    method = method or est.get("cov_method", "ledoit_wolf")
    if method == "ledoit_wolf":
        return covariance_matrices(returns)["ledoit_wolf"]
    if method in ("muestral", "ewma"):
        return covariance_matrices(returns)[method]
    if method == "mp_denoised":
        return mp_denoised_cov(returns)
    if method == "ewma_denoised":
        return hybrid_cov(returns, ewma_vols(
            returns, int(est.get("ewma_halflife", 60))))
    if method == "garch_denoised":
        return hybrid_cov(returns, garch_vols(returns))
    raise ValueError(f"estimation.cov_method desconocido: {method!r}")


# --- Diagnóstico PCA factorial ----------------------------------------------

def pca_factor_decomposition(cov: pd.DataFrame, k: int | None = None,
                             var_target: float = 0.90) -> dict:
    """Sigma ≈ B Sigma_f B' + D con B = eigenvectores top-k, Sigma_f =
    diag(eigenvalores top-k), D = diag(residuo diagonal). Diagnóstico:
    cuánta varianza explican los factores y qué queda idiosincrásico."""
    S = cov.values
    vals, vecs = np.linalg.eigh(S)
    order = np.argsort(vals)[::-1]
    vals, vecs = vals[order], vecs[:, order]
    total = vals.sum()
    var_exp = np.cumsum(vals) / total if total > 0 else np.zeros_like(vals)
    if k is None:
        k = int(np.searchsorted(var_exp, var_target) + 1)
    k = max(1, min(k, len(vals)))
    B = vecs[:, :k]
    sigma_f = np.diag(vals[:k])
    resid_diag = np.diag(S) - np.sum(B ** 2 * vals[:k], axis=1)
    return {
        "k": k,
        "eigenvalues": vals,
        "var_explained_cum": var_exp,
        "B": pd.DataFrame(B, index=cov.index,
                          columns=[f"factor_{i+1}" for i in range(k)]),
        "sigma_f": sigma_f,
        "D_diag": pd.Series(np.clip(resid_diag, 0, None), index=cov.index),
        "recon_diag_max_err": float(np.abs(
            np.diag(B @ sigma_f @ B.T) + np.clip(resid_diag, 0, None)
            - np.diag(S)).max()),
    }


def cov_diagnostics(mats: dict[str, pd.DataFrame]) -> pd.DataFrame:
    rows = {}
    for name, m in mats.items():
        eig = np.linalg.eigvalsh(m.values)
        rows[name] = {
            "condicion": float(eig.max() / max(eig.min(), 1e-12)),
            "eigen_min": float(eig.min()), "eigen_max": float(eig.max()),
            "vol_media_implicita": float(np.sqrt(np.diag(m.values)).mean()),
        }
    return pd.DataFrame(rows).T
