"""Optimizadores de portafolio (scipy SLSQP con gradientes analíticos).

Long-only, totalmente invertido, topes por activo y por sector (acciones).
HRP implementado según López de Prado (2016).
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.cluster.hierarchy import linkage
from scipy.optimize import minimize
from scipy.spatial.distance import squareform


def _bounds(tickers, cfg):
    etfs = set(cfg["etfs"])
    return [(0.0, cfg["constraints"]["max_weight_etf"] if t in etfs
             else cfg["constraints"]["max_weight_stock"]) for t in tickers]


def _sector_constraints(tickers, cfg):
    cap = cfg["constraints"]["sector_cap_stocks"]
    sectors = cfg.get("sectors", {})
    cons = []
    for sec in sorted(set(sectors.values())):
        idx = [i for i, t in enumerate(tickers) if sectors.get(t) == sec]
        if len(idx) > 1:
            cons.append({"type": "ineq",
                         "fun": lambda w, idx=idx: cap - w[idx].sum(),
                         "jac": lambda w, idx=idx: -np.isin(np.arange(len(w)), idx).astype(float)})
    return cons


def _solve(obj, jac, n, tickers, cfg):
    cons = [{"type": "eq", "fun": lambda w: w.sum() - 1,
             "jac": lambda w: np.ones_like(w)}] + _sector_constraints(tickers, cfg)
    res = minimize(obj, np.full(n, 1 / n), jac=jac, bounds=_bounds(tickers, cfg),
                   constraints=cons, method="SLSQP",
                   options={"maxiter": 500, "ftol": 1e-10})
    if not res.success:
        raise RuntimeError(
            f"Optimización SLSQP no convergió (status={res.status}): {res.message}")
    w = np.clip(res.x, 0, None)
    if not np.isfinite(w).all() or w.sum() <= 0:
        raise RuntimeError("Optimización SLSQP devolvió pesos no finitos o suma <= 0")
    return w / w.sum()


def min_variance(mu, cov, tickers, cfg):
    S = cov.values
    return _solve(lambda w: w @ S @ w, lambda w: 2 * S @ w, len(tickers), tickers, cfg)


def max_sharpe(mu, cov, tickers, cfg, rf):
    S, m = cov.values, mu.values - rf
    def obj(w):
        return -(w @ m) / np.sqrt(w @ S @ w)
    def jac(w):
        v = w @ S @ w
        return -(m * np.sqrt(v) - (w @ m) * (S @ w) / np.sqrt(v)) / v
    return _solve(obj, jac, len(tickers), tickers, cfg)


def utility(mu, cov, tickers, cfg, lam, gamma=0.03):
    """Utilidad media-varianza + regularización de entropía (gamma) para
    evitar concentraciones extremas por error de estimación."""
    S, m = cov.values, mu.values
    eps = 1e-10
    return _solve(
        lambda w: -(w @ m - lam / 2 * w @ S @ w - gamma * np.sum(w * np.log(w + eps))),
        lambda w: -(m - lam * S @ w - gamma * (np.log(w + eps) + 1)),
        len(tickers), tickers, cfg)


def risk_parity(mu, cov, tickers, cfg):
    """Iguala contribuciones al riesgo NORMALIZADAS: rc_i / sum(rc) = 1/n,
    con rc_i = w_i (Σw)_i. Objetivo: sum((rc_i/σ²_p − 1/n)²), bien escalado
    (el objetivo sin normalizar es ~σ⁴ y SLSQP se detiene por ftol)."""
    S = cov.values
    n = len(tickers)
    def obj(w):
        rc = w * (S @ w)
        rcn = rc / rc.sum()
        return np.sum((rcn - 1 / n) ** 2)
    def jac(w):
        Sw = S @ w
        rc = w * Sw
        v = rc.sum()                      # varianza del portafolio
        rcn = rc / v
        g = 2 * (rcn - 1 / n)             # d obj / d rcn
        # d rcn = (d rc − rcn d v)/v;  d rc = diag(Sw)dw + diag(w)S dw;  d v = 2 Sw·dw
        return (g * Sw + S @ (g * w) - 2 * Sw * (rcn @ g)) / v
    return _solve(obj, jac, n, tickers, cfg)


def max_diversification(mu, cov, tickers, cfg):
    S = cov.values
    vols = np.sqrt(np.diag(S))
    def obj(w):
        return -(w @ vols) / np.sqrt(w @ S @ w)
    def jac(w):
        v = w @ S @ w
        return -(vols * np.sqrt(v) - (w @ vols) * (S @ w) / np.sqrt(v)) / v
    return _solve(obj, jac, len(tickers), tickers, cfg)


def equal_weight(mu, cov, tickers, cfg):
    return np.full(len(tickers), 1 / len(tickers))


def _quasi_diag(link):
    link = link.astype(int)
    sort_ix = pd.Series([link[-1, 0], link[-1, 1]])
    num_items = link[-1, 3]
    while sort_ix.max() >= num_items:
        sort_ix.index = range(0, len(sort_ix) * 2, 2)
        df0 = sort_ix[sort_ix >= num_items]
        i, j = df0.index, df0.values - num_items
        sort_ix[i] = link[j, 0]
        sort_ix = pd.concat([sort_ix, pd.Series(link[j, 1], index=i + 1)]).sort_index()
        sort_ix.index = range(len(sort_ix))
    return sort_ix.tolist()


def hrp(mu, cov, tickers, cfg):
    corr = cov / np.outer(np.sqrt(np.diag(cov)), np.sqrt(np.diag(cov)))
    dist = np.sqrt(np.clip((1 - corr.values) / 2, 0, None))
    np.fill_diagonal(dist, 0)
    link = linkage(squareform(dist, checks=False), method="single")
    order = _quasi_diag(link)
    w = pd.Series(1.0, index=order)
    clusters = [order]
    while clusters:
        clusters = [c[k:k + len(c) // 2] if k == 0 else c[len(c) // 2:]
                    for c in clusters if len(c) > 1 for k in (0, 1)]
        for i in range(0, len(clusters), 2):
            c1, c2 = clusters[i], clusters[i + 1]
            def cvar(c):
                sub = cov.values[np.ix_(c, c)]
                iv = 1 / np.diag(sub)
                iv /= iv.sum()
                return float(iv @ sub @ iv)
            alpha = 1 - cvar(c1) / (cvar(c1) + cvar(c2))
            w[c1] *= alpha
            w[c2] *= 1 - alpha
    out = np.zeros(len(tickers))
    out[w.index.values] = w.values
    # topes por activo (redistribución iterativa original)
    caps = np.array([b[1] for b in _bounds(tickers, cfg)])
    for _ in range(50):
        excess = np.clip(out - caps, 0, None).sum()
        if excess < 1e-10:
            break
        out = np.minimum(out, caps)
        room = caps - out
        out += excess * room / room.sum()
    out = out / out.sum()
    # solo si algún sector viola su tope se proyecta sobre ambos topes;
    # así el cambio no altera pesos cuando el tope sectorial no muerde
    cap_sec = cfg["constraints"]["sector_cap_stocks"]
    sectors = cfg.get("sectors", {})
    for sec in set(sectors.values()):
        idx = [i for i, t in enumerate(tickers) if sectors.get(t) == sec]
        if out[idx].sum() > cap_sec + 1e-9:
            return _apply_caps(out, tickers, cfg)
    return out


def _apply_caps(w: np.ndarray, tickers, cfg) -> np.ndarray:
    """Proyección iterativa sobre topes por activo Y por sector (acciones):
    recorta excesos y redistribuye solo a activos con espacio en ambos
    topes. HRP crudo no conoce restricciones; sin esto podía violar el
    tope sectorial que sí cumplen los demás optimizadores."""
    caps = np.array([b[1] for b in _bounds(tickers, cfg)])
    cap_sec = cfg["constraints"]["sector_cap_stocks"]
    sectors = cfg.get("sectors", {})
    groups = {}
    for i, t in enumerate(tickers):
        if sectors.get(t):
            groups.setdefault(sectors[t], []).append(i)
    out = np.clip(w, 0, None)
    out = out / out.sum()
    for _ in range(200):
        excess = 0.0
        over = np.clip(out - caps, 0, None)
        excess += over.sum(); out -= over
        for idx in groups.values():
            tot = out[idx].sum()
            if tot > cap_sec + 1e-12:
                cut = (tot - cap_sec) * out[idx] / tot
                out[idx] -= cut; excess += cut.sum()
        if excess < 1e-12:
            break
        room = caps - out
        for idx in groups.values():
            room_sec = cap_sec - out[idx].sum()
            if room_sec < room[idx].sum():
                room[idx] *= max(room_sec, 0) / room[idx].sum() \
                    if room[idx].sum() > 0 else 0
        room = np.clip(room, 0, None)
        if room.sum() <= 1e-12:
            raise RuntimeError("HRP: sin espacio para redistribuir bajo topes")
        out += excess * room / room.sum()
    return out / out.sum()


OPTIMIZERS = {
    "min_varianza": min_variance,
    "max_sharpe": lambda mu, cov, t, cfg, rf=0.04: max_sharpe(mu, cov, t, cfg, rf),
    "risk_parity": risk_parity,
    "hrp": hrp,
    "max_diversificacion": max_diversification,
    "equal_weight": equal_weight,
}


def portfolio_stats(w, mu, cov, rf):
    ret = float(w @ mu.values)
    vol = float(np.sqrt(w @ cov.values @ w))
    return {"ret_esperado_anual": ret, "vol_anual": vol,
            "sharpe_esperado": (ret - rf) / vol if vol else np.nan}
