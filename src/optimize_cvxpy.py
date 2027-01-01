"""Motor convexo cvxpy (v2 fase 3): utilidad regularizada, robusto SOCP,
mean-CVaR (Rockafellar-Uryasev) y NCO.

Formulación utilidad (perfiles):
  max  w'mu - lam/2 w'Sigma w - gamma_l2||w||2^2
       - gamma_turn||w-w_prev||1 + gamma_ent*sum(entr(w))
  s.a. suma w = 1, 0 <= w <= tope_activo, topes consolidados sector/clase.
w_prev es el peso DERIVADO (drifted) conocido antes del rebalanceo: causal.
La entropía es opcional y viene apagada (gamma_ent=0) para aislar el
efecto de L2/turnover frente al SLSQP v1, que sí la llevaba (0.03).

Posición mínima: selección iterativa de soporte DENTRO del motor: se
resuelve, se fijan a cero los pesos en (0, min_weight) y se re-resuelve
restringido, hasta que no queda polvo. No es mixto-entero (sin binarias),
pero a diferencia del post-proceso v1 la redistribución la decide el
optimizador con el objetivo completo (incl. turnover), no una proyección.
Si la restricción de soporte vuelve infactible el problema, se cae al
post-proceso apply_min_weight documentado (min_weight cede ante topes).

Robusto SOCP: max w'mu - kappa||Sigma_mu^{1/2} w||2 - lam/2 w'Sigma w
- penalizaciones. Sigma_mu = incertidumbre de estimación de mu del
estimador encogido: (1-anchor_shrink)^2 * Sigma / años_ventana, porque
Var(mu_hat anual) = Sigma/años y el encogimiento escala la desviación
por (1-shrink). kappa en config (adimensional, ~cuantiles del elipsoide).

Mean-CVaR: min CVaR_alpha(pérdida diaria histórica reciente)
+ gamma_turn_cvar||w-w_prev||1  s.a. w'mu >= rf + prima_objetivo, topes.
LP de Rockafellar-Uryasev: min zeta + 1/((1-alpha)T) sum u_t,
u_t >= -r_t'w - zeta, u_t >= 0.

NCO (López de Prado): clusters por correlación (linkage average sobre
distancia sqrt((1-rho)/2)), intra-cluster min-varianza regularizada L2,
inter-cluster min-varianza sobre la covarianza de portafolios-cluster
con topes consolidados como restricciones lineales en pesos-cluster.
"""
from __future__ import annotations

import logging

import numpy as np
import pandas as pd
from scipy.cluster.hierarchy import fcluster, linkage
from scipy.spatial.distance import squareform

from .optimize import _bounds, apply_min_weight, cap_groups


def _cfg_opt(cfg: dict) -> dict:
    return (cfg.get("optimizer", {}) or {})


_log = logging.getLogger(__name__)


def psd_clip_report(S: np.ndarray) -> tuple[np.ndarray, dict]:
    """Proyección PSD por recorte de eigenvalores + magnitud del recorte.

    Fase 0 v3 (auditoría §3.2): antes el recorte enmascaraba una Sigma
    no-PSD sin reportarla. Devuelve (S_psd, info) con eigen_min, masa
    recortada sum|lambda_-| y su tamaño relativo a la traza; _psd loguea
    warning si el recorte es material (>1e-10 relativo)."""
    S = (S + S.T) / 2
    vals, vecs = np.linalg.eigh(S)
    neg = vals[vals < 0]
    clip = float(-neg.sum()) if len(neg) else 0.0
    traza = float(np.trace(S))
    info = {"eigen_min": float(vals.min()) if len(vals) else 0.0,
            "n_eigen_negativos": int(len(neg)),
            "masa_recortada": clip,
            "masa_recortada_rel_traza": clip / traza if traza > 0 else clip}
    return vecs @ np.diag(np.clip(vals, 0, None)) @ vecs.T, info


def _psd(S: np.ndarray) -> np.ndarray:
    out, info = psd_clip_report(S)
    _psd.last_info = info  # inspeccionable sin romper la API
    if info["masa_recortada_rel_traza"] > 1e-10:
        _log.warning(
            "_psd recortó eigenvalores negativos: eigen_min=%.3e, "
            "masa=%.3e (%.3e de la traza); Sigma de entrada no era PSD",
            info["eigen_min"], info["masa_recortada"],
            info["masa_recortada_rel_traza"])
    return out


def _solve_cvxpy(prob) -> np.ndarray:
    import cvxpy as cp
    prob.solve(solver=cp.CLARABEL)
    if prob.status not in ("optimal", "optimal_inaccurate"):
        raise RuntimeError(f"cvxpy no óptimo: status={prob.status}")
    return prob


def _constraints(w, tickers, cfg, fixed_zero=None):
    import cvxpy as cp
    caps = np.array([b[1] for b in _bounds(tickers, cfg)])
    cons = [cp.sum(w) == 1, w >= 0, w <= caps]
    for _name, idx, cap in cap_groups(tickers, cfg):
        if len(idx) == len(tickers):
            continue
        cons.append(cp.sum(w[idx]) <= cap)
    if fixed_zero is not None and fixed_zero.any():
        cons.append(w[np.where(fixed_zero)[0]] == 0)
    return cons


def _clean(w: np.ndarray) -> np.ndarray:
    w = np.clip(np.asarray(w, dtype=float).ravel(), 0, None)
    w[w < 1e-9] = 0.0
    return w / w.sum()


def _iterative_support(solve_fn, tickers, cfg) -> np.ndarray:
    """solve_fn(fixed_zero) -> w crudo. Poda polvo re-resolviendo."""
    min_w = float(cfg["constraints"].get("min_weight", 0.0) or 0.0)
    fixed = np.zeros(len(tickers), dtype=bool)
    w = _clean(solve_fn(fixed))
    if min_w <= 0:
        return w
    for _ in range(len(tickers) + 2):
        dust = (w > 0) & (w < min_w - 1e-9) & ~fixed
        if not dust.any():
            return w
        fixed = fixed | dust
        if fixed.all():
            break
        try:
            w_new = _clean(solve_fn(fixed))
        except Exception:  # noqa: BLE001 - soporte infactible: fallback
            break
        w = w_new
    # fallback documentado: post-proceso v1 (verifica topes, cede si hace falta)
    return apply_min_weight(w, tickers, cfg)


def utility_cvxpy(mu, cov, tickers, cfg, lam, w_prev=None,
                  gamma_l2=None, gamma_turnover=None, gamma_entropy=None):
    import cvxpy as cp
    oc = _cfg_opt(cfg)
    gamma_l2 = float(oc.get("gamma_l2", 0.02) if gamma_l2 is None else gamma_l2)
    gamma_turnover = float(oc.get("gamma_turnover", 0.005)
                           if gamma_turnover is None else gamma_turnover)
    gamma_entropy = float(oc.get("gamma_entropy", 0.0)
                          if gamma_entropy is None else gamma_entropy)
    m, S = mu.values.astype(float), _psd(cov.values.astype(float))
    wp = np.zeros(len(tickers)) if w_prev is None else np.asarray(w_prev, float)

    def solve_fn(fixed):
        w = cp.Variable(len(tickers))
        obj = m @ w - lam / 2 * cp.quad_form(w, cp.psd_wrap(S)) \
            - gamma_l2 * cp.sum_squares(w) \
            - gamma_turnover * cp.norm1(w - wp)
        if gamma_entropy > 0:
            obj = obj + gamma_entropy * cp.sum(cp.entr(w))
        prob = cp.Problem(cp.Maximize(obj), _constraints(w, tickers, cfg, fixed))
        _solve_cvxpy(prob)
        return w.value

    return _iterative_support(solve_fn, tickers, cfg)


def sigma_mu(cov: pd.DataFrame, cfg: dict, n_obs: int | None) -> np.ndarray:
    """Incertidumbre de mu: (1-shrink)^2 * Sigma / años de ventana."""
    est = cfg.get("estimation", {}) or {}
    shrink = float(est.get("anchor_shrink", 0.7))
    years = max((n_obs or 756) / 252.0, 0.25)
    return _psd(cov.values.astype(float)) * (1 - shrink) ** 2 / years


def robust_cvxpy(mu, cov, tickers, cfg, lam, w_prev=None, kappa=None,
                 n_obs=None, gamma_l2=None, gamma_turnover=None):
    import cvxpy as cp
    oc = _cfg_opt(cfg)
    kappa = float(oc.get("robust_kappa", 1.0) if kappa is None else kappa)
    gamma_l2 = float(oc.get("gamma_l2", 0.02) if gamma_l2 is None else gamma_l2)
    gamma_turnover = float(oc.get("gamma_turnover", 0.005)
                           if gamma_turnover is None else gamma_turnover)
    m, S = mu.values.astype(float), _psd(cov.values.astype(float))
    Smu = sigma_mu(cov, cfg, n_obs)
    vals, vecs = np.linalg.eigh(Smu)
    root = vecs @ np.diag(np.sqrt(np.clip(vals, 0, None))) @ vecs.T
    wp = np.zeros(len(tickers)) if w_prev is None else np.asarray(w_prev, float)

    def solve_fn(fixed):
        w = cp.Variable(len(tickers))
        obj = m @ w - kappa * cp.norm(root @ w, 2) \
            - lam / 2 * cp.quad_form(w, cp.psd_wrap(S)) \
            - gamma_l2 * cp.sum_squares(w) \
            - gamma_turnover * cp.norm1(w - wp)
        prob = cp.Problem(cp.Maximize(obj), _constraints(w, tickers, cfg, fixed))
        _solve_cvxpy(prob)
        return w.value

    return _iterative_support(solve_fn, tickers, cfg)


def mean_cvar_cvxpy(mu, cov, tickers, cfg, rf=0.04, returns=None,
                    w_prev=None, alpha=None, gamma_turnover=None):
    import cvxpy as cp
    if returns is None or len(returns) < 60:
        raise ValueError("mean-CVaR necesita retornos históricos recientes")
    oc = _cfg_opt(cfg)
    alpha = float(oc.get("cvar_alpha", 0.95) if alpha is None else alpha)
    gamma_turnover = float(oc.get("gamma_turnover_cvar", 0.001)
                           if gamma_turnover is None else gamma_turnover)
    target = rf + float(oc.get("cvar_target_premium", 0.02))
    R = returns[tickers].values.astype(float)  # escenarios diarios recientes
    m = mu.values.astype(float)
    wp = np.zeros(len(tickers)) if w_prev is None else np.asarray(w_prev, float)
    T = len(R)

    def solve_fn(fixed):
        w = cp.Variable(len(tickers))
        zeta = cp.Variable()
        u = cp.Variable(T)
        cvar = zeta + cp.sum(u) / ((1 - alpha) * T)
        cons = _constraints(w, tickers, cfg, fixed) + [
            u >= -R @ w - zeta, u >= 0, m @ w >= target]
        obj = cvar + gamma_turnover * cp.norm1(w - wp)
        prob = cp.Problem(cp.Minimize(obj), cons)
        _solve_cvxpy(prob)
        return w.value

    return _iterative_support(solve_fn, tickers, cfg)


def correlation_clusters(cov: pd.DataFrame, k: int) -> list[list[int]]:
    S = cov.values.astype(float)
    d = np.sqrt(np.clip(np.diag(S), 1e-16, None))
    corr = np.clip(S / np.outer(d, d), -1, 1)
    dist = np.sqrt(np.clip((1 - corr) / 2, 0, None))
    np.fill_diagonal(dist, 0)
    link = linkage(squareform(dist, checks=False), method="average")
    labels = fcluster(link, t=k, criterion="maxclust")
    return [sorted(np.where(labels == c)[0].tolist())
            for c in sorted(set(labels)) if (labels == c).any()]


def _min_var_regularized(S_sub: np.ndarray, gamma_l2: float,
                         caps: np.ndarray | None = None,
                         extra_cons_fn=None) -> np.ndarray:
    import cvxpy as cp
    n = S_sub.shape[0]
    if n == 1:
        return np.array([1.0])
    w = cp.Variable(n)
    cons = [cp.sum(w) == 1, w >= 0]
    if caps is not None:
        cons.append(w <= caps)
    if extra_cons_fn is not None:
        cons += extra_cons_fn(w)
    obj = cp.quad_form(w, cp.psd_wrap(_psd(S_sub))) + gamma_l2 * cp.sum_squares(w)
    prob = cp.Problem(cp.Minimize(obj), cons)
    _solve_cvxpy(prob)
    return _clean(w.value)


def nco_cvxpy(mu, cov, tickers, cfg, w_prev=None, n_clusters=None,
              gamma_l2=None):
    """NCO: intra min-var regularizada por cluster; inter min-var sobre
    covarianza de clusters con topes consolidados lineales en pesos-cluster.
    w_prev no entra (NCO clásico no penaliza turnover; documentado)."""
    oc = _cfg_opt(cfg)
    gamma_l2 = float(oc.get("gamma_l2", 0.02) if gamma_l2 is None else gamma_l2)
    n = len(tickers)
    k = int(n_clusters or oc.get("nco_clusters") or max(2, round(np.sqrt(n))))
    k = max(2, min(k, n))
    clusters = correlation_clusters(cov, k)
    S = cov.values.astype(float)
    # intra: min-var + L2 (tope intra holgado 60% si el cluster lo permite)
    W = np.zeros((n, len(clusters)))  # columnas = portafolio de cada cluster
    for j, idx in enumerate(clusters):
        caps = np.full(len(idx), max(0.6, 1.0 / len(idx)))
        W[idx, j] = _min_var_regularized(S[np.ix_(idx, idx)], gamma_l2, caps=caps)
    cov_clusters = W.T @ S @ W
    asset_caps = np.array([b[1] for b in _bounds(tickers, cfg)])

    def extra(wc):
        import cvxpy as cp
        cons = [W @ wc <= asset_caps]
        for _name, idx, cap in cap_groups(tickers, cfg):
            if len(idx) == n:
                continue
            cons.append(cp.sum((W @ wc)[idx]) <= cap)
        return cons

    wc = _min_var_regularized(cov_clusters, gamma_l2, extra_cons_fn=extra)
    w = _clean(W @ wc)
    # min_weight: post-proceso verificando topes (NCO no re-resuelve soporte
    # porque rompería la estructura intra/inter; documentado)
    return apply_min_weight(w, tickers, cfg)
