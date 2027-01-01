"""Optimizadores de portafolio (scipy SLSQP con gradientes analíticos).

Long-only, totalmente invertido, topes por activo y —v2 fase 1— topes
consolidados por sector (ETF sectorial + acciones del mismo sector) y por
clase de activo, más posición mínima (0 o >= min_weight) como post-proceso.
HRP implementado según López de Prado (2016).
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.cluster.hierarchy import linkage
from scipy.optimize import minimize
from scipy.spatial.distance import squareform


def _etf_set(cfg) -> set:
    out = set(cfg.get("etfs", []))
    for u in (cfg.get("universes") or {}).values():
        out.update(u.get("etfs", []))
    return out


def _bounds(tickers, cfg):
    etfs = _etf_set(cfg)
    return [(0.0, cfg["constraints"]["max_weight_etf"] if t in etfs
             else cfg["constraints"]["max_weight_stock"]) for t in tickers]


def cap_groups(tickers, cfg) -> list[tuple[str, list[int], float]]:
    """Grupos con tope consolidado (v2 fase 1): (nombre, índices, tope).

    - Sector: ETF sectorial + acciones del mismo sector comparten tope
      (sector_cap; en v1 solo sumaban las acciones, así que XLK 35% +
      acciones tech 40% podía dar 75% en tecnología).
    - Clase de activo: equity/bonds/long_bonds/gold_commod con topes
      holgados de config (asset_class_caps).
    Un grupo que cubre TODO el universo se excluye: su tope (<1) seria
    incompatible con suma=1 (p. ej. sleeve solo_acciones, todo equity
    con tope de clase 95%: el tope no puede morder ahi)."""
    cons = cfg["constraints"]
    groups: list[tuple[str, list[int], float]] = []
    n = len(tickers)
    sectors = cfg.get("sectors", {})
    cap_sec = cons.get("sector_cap", cons.get("sector_cap_stocks", 1.0))
    for sec in sorted(set(sectors.values())):
        idx = [i for i, t in enumerate(tickers) if sectors.get(t) == sec]
        if idx and len(idx) < n:
            groups.append((f"sector:{sec}", idx, float(cap_sec)))
    class_caps = cons.get("asset_class_caps", {}) or {}
    for cls, members in (cfg.get("asset_classes", {}) or {}).items():
        if cls not in class_caps:
            continue
        member_set = set(members)
        idx = [i for i, t in enumerate(tickers) if t in member_set]
        if idx and len(idx) < n:
            groups.append((f"clase:{cls}", idx, float(class_caps[cls])))
    return groups


def _group_constraints(tickers, cfg):
    cons = []
    for _name, idx, cap in cap_groups(tickers, cfg):
        if len(idx) == len(tickers):
            continue  # grupo = todo el universo: suma 1, tope debe ser >=1
        cons.append({"type": "ineq",
                     "fun": lambda w, idx=idx, cap=cap: cap - w[idx].sum(),
                     "jac": lambda w, idx=idx: -np.isin(
                         np.arange(len(w)), idx).astype(float)})
    return cons


# compatibilidad: nombre v1
_sector_constraints = _group_constraints


def _apply_caps(w: np.ndarray, tickers, cfg, fixed_zero=None) -> np.ndarray:
    """Proyección iterativa sobre topes por activo Y por grupo consolidado
    (sector/clase): recorta excesos y redistribuye solo a activos con
    espacio en todos sus topes. HRP crudo no conoce restricciones."""
    caps = np.array([b[1] for b in _bounds(tickers, cfg)])
    groups = cap_groups(tickers, cfg)
    # Fase 0 v3: factibilidad previa explícita (antes el bucle podía salir
    # sin converger y renormalizar en silencio violando topes, §3.2).
    caps_eff = caps.copy()
    if fixed_zero is not None:
        caps_eff = np.where(fixed_zero, 0.0, caps_eff)
    if caps_eff.sum() < 1.0 - 1e-12:
        raise RuntimeError(
            f"_apply_caps infactible: suma de topes por activo "
            f"{caps_eff.sum():.4f} < 1")
    for _name, idx, cap in groups:
        fuera = np.ones(len(tickers), dtype=bool); fuera[idx] = False
        maximo = cap + caps_eff[fuera].sum()
        if maximo < 1.0 - 1e-12:
            raise RuntimeError(
                f"_apply_caps infactible: tope {_name}={cap:.4f} + topes "
                f"fuera del grupo {caps_eff[fuera].sum():.4f} < 1")
    out = np.clip(w, 0, None)
    if fixed_zero is not None:
        out = np.where(fixed_zero, 0.0, out)  # podadas por min_weight: no resucitan
    if out.sum() <= 0:
        raise RuntimeError("Pesos sin masa positiva para proyectar")
    out = out / out.sum()
    for _ in range(500):
        excess = 0.0
        over = np.clip(out - caps, 0, None)
        excess += over.sum(); out -= over
        for _name, idx, cap in groups:
            tot = out[idx].sum()
            if tot > cap + 1e-12:
                cut = (tot - cap) * out[idx] / tot
                out[idx] -= cut; excess += cut.sum()
        if excess < 1e-12:
            break
        room = np.clip(caps - out, 0, None)
        if fixed_zero is not None:
            # antes de escalar por grupo: si no, el espacio de los podados
            # aplasta el de los supervivientes del mismo grupo
            room = np.where(fixed_zero, 0.0, room)
        # escalar el espacio de cada grupo a su margen restante (varias
        # pasadas porque un activo pertenece a sector y clase a la vez)
        for _ in range(10):
            changed = False
            for _name, idx, cap in groups:
                room_grp = cap - out[idx].sum()
                if room[idx].sum() > room_grp + 1e-15:
                    room[idx] *= max(room_grp, 0.0) / room[idx].sum() \
                        if room[idx].sum() > 0 else 0.0
                    changed = True
            if not changed:
                break
        room = np.clip(room, 0, None)
        if room.sum() <= 1e-12:
            raise RuntimeError("Sin espacio para redistribuir bajo topes "
                               "(¿topes de grupo incompatibles con suma 1?)")
        out += excess * room / room.sum()
    out = out / out.sum()
    # Verificación final: nunca devolver pesos que violen topes en silencio.
    viol = [float(np.max(out - caps)) if len(out) else 0.0,
            float(-np.min(out)) if len(out) else 0.0,
            abs(float(out.sum()) - 1.0)]
    for _name, idx, cap in groups:
        viol.append(float(out[idx].sum() - cap))
    if fixed_zero is not None and fixed_zero.any():
        viol.append(float(np.max(np.abs(out[fixed_zero]))))
    if not np.isfinite(out).all() or max(viol) > 1e-9:
        raise RuntimeError(
            f"_apply_caps no convergió a un punto factible "
            f"(violación máxima {max(viol):.3e}); no se devuelven pesos "
            f"que violen topes en silencio")
    return out


def apply_min_weight(w: np.ndarray, tickers, cfg) -> np.ndarray:
    """Posición mínima (v2 fase 1): pesos en (0, min_weight) se podan a 0
    y su masa se redistribuye bajo topes. Es un post-proceso documentado,
    no una restricción mixta-entera (eso sería fase 3 con cvxpy)."""
    min_w = float(cfg["constraints"].get("min_weight", 0.0) or 0.0)
    out = np.clip(np.asarray(w, dtype=float), 0, None)
    out = out / out.sum()
    if min_w <= 0:
        return _apply_caps(out, tickers, cfg)
    w0 = out.copy()
    pruned = np.zeros(len(out), dtype=bool)
    exempt = np.zeros(len(out), dtype=bool)  # restauradas por factibilidad
    for _ in range(4 * len(out) + 10):
        small = (out > 0) & (out < min_w - 1e-12) & ~exempt
        if small.any():
            pruned |= small
            if pruned.all():
                raise RuntimeError("min_weight incompatible: todas las "
                                   "posiciones quedarían podadas")
            out = np.where(pruned, 0.0, out)
        try:
            # redistribuir bajo topes sin resucitar podadas (fixed_zero)
            out = _apply_caps(out, tickers, cfg, fixed_zero=pruned)
        except RuntimeError:
            if not pruned.any():
                raise
            # min_weight cede ante la factibilidad de topes: si los
            # supervivientes no pueden sumar 1 bajo topes (p. ej. todo lo
            # demás era <1% y el sector superviviente tiene tope 40%), se
            # restaura la podada de mayor peso original y se reintenta.
            idx = int(np.argmax(np.where(pruned, w0, -np.inf)))
            pruned[idx] = False
            exempt[idx] = True
            out[idx] = min_w
            continue
        if not ((out > 0) & (out < min_w - 1e-12) & ~exempt).any():
            break
    return out


def _finalize(w, tickers, cfg):
    """Post-proceso común: topes consolidados + posición mínima. Si nada
    muerde, es (casi) identidad."""
    return apply_min_weight(np.asarray(w, dtype=float), tickers, cfg)


def _solve(obj, jac, n, tickers, cfg):
    cons = [{"type": "eq", "fun": lambda w: w.sum() - 1,
             "jac": lambda w: np.ones_like(w)}] + _group_constraints(tickers, cfg)
    res = minimize(obj, np.full(n, 1 / n), jac=jac, bounds=_bounds(tickers, cfg),
                   constraints=cons, method="SLSQP",
                   options={"maxiter": 500, "ftol": 1e-10})
    if not res.success:
        raise RuntimeError(
            f"Optimización SLSQP no convergió (status={res.status}): {res.message}")
    w = np.clip(res.x, 0, None)
    if not np.isfinite(w).all() or w.sum() <= 0:
        raise RuntimeError("Optimización SLSQP devolvió pesos no finitos o suma <= 0")
    return _finalize(w / w.sum(), tickers, cfg)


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
    # v2 fase 3: HRP EXENTO de min_weight (constraints.hrp_min_weight_exempt,
    # default true): la ablación fase 1 mostró que podar el polvo <1% de
    # 46 activos cada mes rompe la jerarquía (Sharpe 0.831->0.437, turnover
    # 0.522->1.263). HRP es por construcción diversificación en muchas
    # posiciones pequeñas; los topes consolidados SÍ se aplican. Los
    # perfiles utility/cvxpy sí quedan sin polvo (aceptación fase 3).
    if cfg["constraints"].get("hrp_min_weight_exempt", True):
        return _apply_caps(out / out.sum(), tickers, cfg)
    return _finalize(out, tickers, cfg)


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
