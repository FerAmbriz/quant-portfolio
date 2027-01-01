"""Asset-Level Research (v3 fases C-G): ficha estadística por activo.

Calcula, desde las series ya descargadas por el pipeline (precios
ajustados + volumen en caché), las variables de la ficha individual:
identidad/contexto, descomposición del estimador de mu activo
(anchor8) y estimadores alternativos NO aditivos (priors por clase,
Black-Litterman Pi/posterior, CAPM solo como experimental no
adoptado), riesgo individual (vol histórica/EWMA/GARCH, VaR/CVaR/EVT,
downside, skew/kurtosis), regresión factorial PROXY con inferencia
(coef/SE/IC/significancia; nunca Fama-French formal: no hay datos de
factores), series rolling mensuales, posición en el portafolio
moderado y contrafactual leave-one-out in-sample (eliminación directa
renormalizada vs reoptimización sin el activo, mismos supuestos).

Reglas: nada inventado (market cap/industria/posterior bayesiano se
declaran no disponibles), cero look-ahead (todo usa datos <= corte),
defaults del sistema intactos (esto es diagnóstico, no cambia pesos).
El contrafactual es in-sample sobre la ventana de estimación: NO es
walk-forward ni recomendación; documentado en cada salida.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

from .covariance import (asset_class_of, black_litterman, class_priors,
                         estimate_cov, estimate_mu, ewma_vols, garch_vols,
                         momentum_views)
from .optimize import portfolio_stats, utility
from .risk import evt_pot_gpd, factor_returns, risk_contributions
from .stats_eda import perf_metrics

TD = 252
ROOT = Path(__file__).resolve().parent.parent


def _f(x) -> float | None:
    try:
        v = float(x)
    except (TypeError, ValueError):
        return None
    return v if np.isfinite(v) else None


def load_volume_cache(tickers, root: Path = ROOT) -> pd.DataFrame:
    """Volumen diario desde la caché cruda Yahoo (data/raw/*.json).

    No descarga nada: si la caché no existe para un ticker, la columna
    queda NaN y la ficha lo declara no disponible."""
    cols = {}
    for t in tickers:
        f = root / "data" / "raw" / f"{t.replace('^', '_')}.json"
        if not f.exists():
            continue
        try:
            payload = json.loads(f.read_text())
            res = payload["chart"]["result"][0]
            ts = (pd.to_datetime(res["timestamp"], unit="s", utc=True)
                  .tz_convert("America/New_York").normalize()
                  .tz_localize(None))
            vol = res["indicators"]["quote"][0].get("volume")
            s = pd.Series(vol, index=ts, dtype=float)
            cols[t] = s[~s.index.duplicated(keep="last")].sort_index()
        except Exception:  # noqa: BLE001 - caché corrupta = no disponible
            continue
    if not cols:
        return pd.DataFrame()
    return pd.DataFrame(cols).sort_index()


def momentum_k_1(returns: pd.DataFrame, months: int) -> pd.Series:
    """Retorno acumulado k-1 meses (sin el último mes), k en {3,6,12}.

    Generaliza covariance.momentum_12_1: ventana [-(k*21), -21)."""
    n = months * 21
    if len(returns) <= n:
        return pd.Series(np.nan, index=returns.columns)
    return (1 + returns.iloc[-n:-21]).prod() - 1


def mu_decomposition(est: pd.DataFrame, cfg: dict, rf: float,
                     cov: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """Descomposición del mu activo + estimadores alternativos.

    Cadena anchor8 (aditiva hasta el clip): mu = 0.3*media_hist +
    0.7*ancla(8%) + tilt_momentum, luego clip [-2%,16%] (paso no
    lineal, se reporta pre/post). Alternativos independientes (NO se
    suman): prior por clase, Pi de Black-Litterman, posterior BL con
    views momentum, CAPM rf+beta*prima (experimental, PR B sin
    mergear: se calcula solo como referencia etiquetada)."""
    est_cfg = cfg.get("estimation", {}) or {}
    shrink = float(est_cfg.get("anchor_shrink", 0.7))
    mw = float(est_cfg.get("momentum_weight", 0.02))
    mu_hist = est.mean() * TD
    mom = momentum_k_1(est, 12)
    z = (mom - mom.mean()) / (mom.std() or 1)
    tilt = (z * mw).clip(-0.04, 0.04)
    pre_clip = (1 - shrink) * mu_hist + shrink * 0.08 + tilt
    mu = estimate_mu(est, cfg, rf, cov=cov)
    prior = class_priors(list(est.columns), cfg, rf)
    previo = black_litterman(cov, cfg)
    views = momentum_views(est, previo["pi"], cfg)
    post = black_litterman(cov, cfg, views=views, w_ref=previo["w_ref"])
    # beta vs SPY en la ventana (para CAPM experimental y ficha)
    beta = pd.Series(np.nan, index=est.columns)
    if "SPY" in est.columns:
        var_m = est["SPY"].var()
        if var_m > 0:
            beta = est.apply(lambda c: c.cov(est["SPY"]) / var_m)
    prima = float((est_cfg.get("priors_premium") or {}).get("equity", 0.05))
    capm = rf + beta * prima
    tabla = pd.DataFrame({
        "media_hist_anual": mu_hist,
        "componente_media": (1 - shrink) * mu_hist,
        "componente_ancla": shrink * 0.08,
        "tilt_momentum": tilt,
        "mu_pre_clip": pre_clip,
        "mu_esperado": mu,
        "prior_clase": prior,
        "bl_pi": previo["pi"],
        "bl_posterior": post["mu"],
        "capm_experimental": capm,
        "beta_spy_ventana": beta,
    })
    return {"tabla": tabla, "shrink": shrink, "momentum_weight": mw}


def factor_proxy_regression(ret: pd.Series, factors: pd.DataFrame,
                            min_obs: int = 252) -> list[dict]:
    """OLS del activo sobre factores PROXY con inferencia clásica.

    Devuelve por factor: coef, error estándar, IC95, t, p, además de
    alfa, R2, n y ventana. Proxies de config validation.factor_proxies
    (promedios de ETFs): NO son factores Fama-French formales."""
    df = pd.concat([ret.rename("y"), factors], axis=1).dropna()
    if len(df) < min_obs or factors.shape[1] == 0:
        return []
    y = df["y"].values
    F = df[factors.columns].values
    X = np.column_stack([np.ones(len(df)), F])
    coef, *_ = np.linalg.lstsq(X, y, rcond=None)
    resid = y - X @ coef
    dof = max(len(df) - X.shape[1], 1)
    s2 = float(resid @ resid) / dof
    try:
        cov_coef = s2 * np.linalg.inv(X.T @ X)
        se = np.sqrt(np.clip(np.diag(cov_coef), 0, None))
    except np.linalg.LinAlgError:
        se = np.full(X.shape[1], np.nan)
    var_y = float(np.var(y, ddof=1))
    r2 = 1 - float(np.var(resid, ddof=1)) / var_y if var_y > 0 else np.nan
    nombres = ["alfa_proxy"] + list(factors.columns)
    filas = []
    for j, nombre in enumerate(nombres):
        t_stat = coef[j] / se[j] if se[j] and np.isfinite(se[j]) else np.nan
        filas.append({
            "factor": nombre, "coef": _f(coef[j]),
            "coef_anualizado": _f(coef[j] * TD) if j == 0 else None,
            "error_estandar": _f(se[j]),
            "ic95_lo": _f(coef[j] - 1.96 * se[j]),
            "ic95_hi": _f(coef[j] + 1.96 * se[j]),
            "t_stat": _f(t_stat),
            "p_valor": _f(2 * (1 - stats.t.cdf(abs(t_stat), dof)))
            if np.isfinite(t_stat) else None,
            "r2": _f(r2), "n_obs": int(len(df)),
            "ventana_desde": str(df.index.min().date()),
            "ventana_hasta": str(df.index.max().date()),
        })
    return filas


def rolling_monthly(prices: pd.DataFrame, returns: pd.DataFrame,
                    volume: pd.DataFrame, cfg: dict) -> dict:
    """Series rolling mensuales por activo (ventana 252d, paso mensual).

    retorno_12m, vol_anual, beta_spy, corr_spy, drawdown (desde máximo
    histórico hasta t), momentum_12_1, autocorr_lag1, skew, kurtosis,
    volumen_medio_21d. Solo pasado: cada punto usa [t-252, t]."""
    acfg = cfg.get("asset_level", {}) or {}
    years = int(acfg.get("rolling_years", 10))
    win = int(acfg.get("rolling_window_days", 252))
    tickers = list(prices.columns)
    r = returns[tickers]
    spy = r["SPY"] if "SPY" in r.columns else None
    idx = r.index
    # fines de mes (último día hábil disponible de cada mes)
    meses = pd.Series(idx, index=idx).groupby(
        [idx.year, idx.month]).max().values
    meses = [pd.Timestamp(m) for m in meses]
    corte = idx.max() - pd.DateOffset(years=years)
    meses = [m for m in meses if m >= corte]
    dd_all = prices[tickers] / prices[tickers].cummax() - 1
    series: dict[str, dict[str, list]] = {t: {
        "retorno_12m": [], "vol_anual": [], "beta_spy": [],
        "corr_spy": [], "drawdown": [], "momentum_12_1": [],
        "autocorr_lag1": [], "skew": [], "kurtosis_exceso": [],
        "volumen_medio_21d": []} for t in tickers}
    fechas = []
    pos = {d: i for i, d in enumerate(idx)}
    for m in meses:
        i = pos.get(m)
        if i is None or i < win:
            continue
        seg = r.iloc[i - win + 1:i + 1]
        fechas.append(str(m.date()))
        vol = seg.std() * np.sqrt(TD)
        ret12 = (1 + seg).prod() - 1
        mom = (1 + r.iloc[i - 251:i - 20]).prod() - 1 if i >= 252 else \
            pd.Series(np.nan, index=tickers)
        for t in tickers:
            s = seg[t].dropna()
            beta = corr = np.nan
            if spy is not None and t != "SPY":
                par = pd.concat([s, spy.loc[s.index]], axis=1).dropna()
                if len(par) > 60 and par.iloc[:, 1].var() > 0:
                    beta = par.iloc[:, 0].cov(par.iloc[:, 1]) / \
                        par.iloc[:, 1].var()
                    corr = par.iloc[:, 0].corr(par.iloc[:, 1])
            elif t == "SPY":
                beta, corr = 1.0, 1.0
            v21 = np.nan
            if volume is not None and t in volume.columns:
                vv = volume[t].loc[:m].tail(21)
                v21 = float(vv.mean()) if len(vv) else np.nan
            d = series[t]
            d["retorno_12m"].append(_f(ret12[t]))
            d["vol_anual"].append(_f(vol[t]))
            d["beta_spy"].append(_f(beta))
            d["corr_spy"].append(_f(corr))
            d["drawdown"].append(_f(dd_all[t].loc[m]))
            d["momentum_12_1"].append(_f(mom[t]))
            d["autocorr_lag1"].append(
                _f(s.autocorr(lag=1)) if len(s) > 60 else None)
            d["skew"].append(_f(s.skew()))
            d["kurtosis_exceso"].append(_f(s.kurtosis()))
            d["volumen_medio_21d"].append(_f(v21))
    return {"fechas": fechas, "ventana_dias": win, "series": series}


def _port_metrics(w: np.ndarray, mu: pd.Series, cov: pd.DataFrame,
                  est: pd.DataFrame, rf: float) -> dict:
    """Métricas in-sample ventana estimación: Sharpe esperado (mu/Sigma),
    vol, CVaR95 histórico 1d de la serie w'r_t, drawdown histórico de la
    ventana con pesos fijos, diversificación (vol / suma w_i sigma_i)."""
    stats_p = portfolio_stats(w, mu, cov, rf)
    port = est.values @ w
    q = np.quantile(port, 0.05)
    cvar95 = -port[port <= q].mean()
    curva = np.cumprod(1 + port)
    maxdd = float((curva / np.maximum.accumulate(curva) - 1).min())
    vols = np.sqrt(np.diag(cov.values))
    div = stats_p["vol_anual"] / float(w @ vols) if w @ vols > 0 else np.nan
    return {
        "ret_esperado_anual": _f(stats_p["ret_esperado_anual"]),
        "vol_anual": _f(stats_p["vol_anual"]),
        "sharpe_esperado": _f(stats_p["sharpe_esperado"]),
        "cvar95_hist_1d": _f(cvar95),
        "max_drawdown_ventana_pesos_fijos": _f(maxdd),
        "ratio_diversificacion": _f(div),
        "n_posiciones_1pct": int((w > 0.01).sum()),
    }


def counterfactual_loo(mu: pd.Series, cov: pd.DataFrame,
                       est: pd.DataFrame, w_mod: np.ndarray,
                       cfg: dict, rf: float) -> dict[str, dict]:
    """Leave-one-out in-sample perfil moderado por activo.

    (a) eliminación directa: w_i=0 y renormalizar el resto.
    (b) reoptimización: utility moderado sin el activo (mismos mu,
        Sigma, topes; el activo excluido queda fuera del universo).
    Turnover del cambio = (1/2)Σ|Δw| una vía vs pesos actuales.
    Diagnóstico: no es walk-forward ni recomendación de venta."""
    tickers = list(mu.index)
    lam = float(cfg["profiles"][cfg.get(
        "asset_level", {}).get("counterfactual_profile", "moderado")])
    base = _port_metrics(w_mod, mu, cov, est, rf)
    out: dict[str, dict] = {}
    for i, t in enumerate(tickers):
        directo = w_mod.copy()
        directo[i] = 0.0
        directo = directo / directo.sum() if directo.sum() > 0 else directo
        resto = [x for x in tickers if x != t]
        try:
            w_re = utility(mu[resto], cov.loc[resto, resto], resto, cfg, lam)
            re_full = np.zeros(len(tickers))
            for j, x in enumerate(resto):
                re_full[tickers.index(x)] = w_re[j]
            reopt = _port_metrics(re_full, mu, cov, est, rf)
            turn_re = float(0.5 * np.abs(re_full - w_mod).sum())
        except Exception as e:  # noqa: BLE001 - registrar, no abortar
            reopt, turn_re = {"error": str(e)}, None
        out[t] = {
            "base_moderado": base,
            "eliminacion_directa": {
                **_port_metrics(directo, mu, cov, est, rf),
                "turnover_cambio_una_via": _f(
                    0.5 * np.abs(directo - w_mod).sum())},
            "reoptimizado_sin_activo": {
                **reopt, "turnover_cambio_una_via": _f(turn_re)},
            "nota": "in-sample ventana de estimación, pesos fijos para "
                    "CVaR/drawdown; no walk-forward, no recomendación",
        }
    return out


def asset_fichas(prices: pd.DataFrame, closes: pd.DataFrame,
                 volume: pd.DataFrame, weights: pd.DataFrame,
                 cfg: dict, rf: float, universo: str,
                 as_of: str) -> dict:
    """Fichas completas de un universo + rolling + correlaciones.

    prices/closes: panel completo (histórico); la ventana de estimación
    es estimation_years, igual que run_weekly. weights: weights.csv del
    corte (todas las estrategias)."""
    tickers = list(weights.index)
    returns_all = prices[tickers].pct_change().replace(
        [np.inf, -np.inf], np.nan)
    est = returns_all.iloc[-cfg["estimation_years"] * TD:] \
        .dropna(axis=1, how="any")
    tickers = list(est.columns)
    cov = estimate_cov(est, cfg)
    mu = estimate_mu(est, cfg, rf, cov=cov)
    desc = mu_decomposition(est, cfg, rf, cov)
    tabla_mu = desc["tabla"]
    corr = est.corr()
    vols_hist = est.std() * np.sqrt(TD)
    vols_ewma = ewma_vols(est, int((cfg.get("estimation", {}) or {})
                                    .get("ewma_halflife", 60)))
    vols_garch = garch_vols(est)
    mom = {k: momentum_k_1(est, k) for k in (3, 6, 12)}
    factores = factor_returns(est, cfg)
    w_mod = weights["perfil_moderado"].reindex(tickers).fillna(0).values
    port_ret = pd.Series(est.values @ w_mod, index=est.index)
    contrib = {perfil: risk_contributions(
        weights[f"perfil_{perfil}"].reindex(tickers).fillna(0).values, cov)
        for perfil in ("conservador", "moderado", "agresivo")
        if f"perfil_{perfil}" in weights.columns}
    # contribución a CVaR95 (Euler sobre escenarios de cola de la ventana)
    q05 = port_ret.quantile(0.05)
    cola = est[port_ret <= q05]
    contrib_cvar = (-(cola.mean() * pd.Series(w_mod, index=tickers))
                    / max(-port_ret[port_ret <= q05].mean(), 1e-12))
    contra = counterfactual_loo(mu, cov, est, w_mod, cfg, rf)
    nombres = cfg.get("asset_names", {}) or {}
    sectores = cfg.get("sectors", {}) or {}
    etfs = set()
    for u in (cfg.get("universes") or {}).values():
        etfs.update(u.get("etfs", []))
    cons = cfg.get("constraints", {}) or {}
    acfg = cfg.get("asset_level", {}) or {}
    top_k = int(acfg.get("corr_top_k", 10))
    fichas = {}
    for t in tickers:
        r = est[t].dropna()
        r_all = returns_all[t].dropna()
        precio = closes[t].dropna().iloc[-1] if t in closes else np.nan
        adv = {}
        for ventana in acfg.get("adv_windows_days", [21, 63]):
            if volume is not None and t in volume.columns:
                vv = volume[t].dropna().tail(int(ventana))
                adv[f"adv_{ventana}d_acciones"] = _f(vv.mean()) \
                    if len(vv) else None
                adv[f"adv_{ventana}d_usd"] = _f(vv.mean() * precio) \
                    if len(vv) and np.isfinite(precio) else None
            else:
                adv[f"adv_{ventana}d_acciones"] = None
                adv[f"adv_{ventana}d_usd"] = None
        var_cvar = {}
        for lv in (0.95, 0.99):
            q = r.quantile(1 - lv)
            var_cvar[f"var{int(lv*100)}_hist_1d"] = _f(-q)
            var_cvar[f"cvar{int(lv*100)}_hist_1d"] = _f(-r[r <= q].mean())
        evt = evt_pot_gpd(r, cfg)
        curva = (1 + r_all).cumprod()
        maxdd_hist = float((curva / curva.cummax() - 1).min()) \
            if len(curva) else np.nan
        top_corr = corr[t].drop(labels=[t]).sort_values(
            key=lambda s: s.abs(), ascending=False).head(top_k)
        pesos_estrategias = {
            c: _f(weights.loc[t, c]) for c in weights.columns
            if t in weights.index}
        fichas[t] = {
            "identidad": {
                "ticker": t, "nombre": nombres.get(t),
                "nombre_estado": "tabla_curada_config_pendiente_revision"
                if t in nombres else "no_disponible",
                "tipo": "ETF" if t in etfs else "accion",
                "clase_activo": asset_class_of(t, cfg),
                "sector": sectores.get(t),
                "industria": None, "industria_estado": "no_disponible",
                "market_cap": None, "market_cap_estado": "no_disponible",
                "universo": universo, "fecha_corte": as_of,
                "precio_cierre": _f(precio),
                "precio_fecha": str(closes[t].dropna().index[-1].date())
                if t in closes and len(closes[t].dropna()) else None,
                **adv,
                "obs_ventana": int(len(r)), "obs_historico": int(len(r_all)),
                "disponibilidad": "ok" if len(r) >= TD else "parcial",
            },
            "retorno_esperado": {
                "media_hist_anual_ventana": _f(tabla_mu.loc[t, "media_hist_anual"]),
                "retorno_geometrico_anual_historico": _f(
                    (curva.iloc[-1] ** (TD / max(len(r_all), 1)) - 1)
                    if len(curva) else np.nan),
                "momentum_12_1": _f(mom[12][t]),
                "momentum_6_1": _f(mom[6][t]),
                "momentum_3_1": _f(mom[3][t]),
                "descomposicion_anchor8": {
                    "componente_media": _f(tabla_mu.loc[t, "componente_media"]),
                    "componente_ancla_8pct": _f(tabla_mu.loc[t, "componente_ancla"]),
                    "tilt_momentum": _f(tabla_mu.loc[t, "tilt_momentum"]),
                    "mu_pre_clip": _f(tabla_mu.loc[t, "mu_pre_clip"]),
                    "mu_esperado_activo": _f(tabla_mu.loc[t, "mu_esperado"]),
                    "shrinkage_coef": desc["shrink"],
                    "shrinkage_target": 0.08,
                    "momentum_weight": desc["momentum_weight"],
                    "nota": "aditiva hasta el clip [-2%,16%]; el clip es "
                            "el paso no lineal (pre/post reportados)"},
                "estimadores_alternativos_no_aditivos": {
                    "prior_clase_rf_mas_prima": _f(tabla_mu.loc[t, "prior_clase"]),
                    "black_litterman_pi": _f(tabla_mu.loc[t, "bl_pi"]),
                    "black_litterman_posterior_views_momentum": _f(
                        tabla_mu.loc[t, "bl_posterior"]),
                    "capm_rf_beta_prima_experimental": _f(
                        tabla_mu.loc[t, "capm_experimental"]),
                    "estado": "experimental_apagado; CAPM solo PR B sin "
                              "mergear, no adoptado",
                    "posterior_bayesiano_intervalos_creibles": None,
                    "posterior_estado": "no_implementado"},
            },
            "riesgo": {
                "vol_hist_anual_ventana": _f(vols_hist[t]),
                "vol_ewma_anual": _f(vols_ewma[t]),
                "vol_garch_anual": _f(vols_garch[t]),
                "beta_spy_ventana": _f(tabla_mu.loc[t, "beta_spy_ventana"]),
                "corr_spy_ventana": _f(corr.loc[t, "SPY"])
                if "SPY" in corr.columns else None,
                "downside_dev_anual": _f(
                    np.sqrt((np.minimum(r, 0) ** 2).mean()) * np.sqrt(TD)),
                **var_cvar,
                "evt_pot_gpd": {k: (_f(v) if isinstance(v, (int, float))
                                    else v) for k, v in evt.items()},
                "max_drawdown_historico": _f(maxdd_hist),
                "skew_ventana": _f(r.skew()),
                "kurtosis_exceso_ventana": _f(r.kurtosis()),
                "corr_portafolio_moderado": _f(r.corr(port_ret)),
                "contrib_riesgo_moderado": _f(
                    contrib["moderado"][t]) if "moderado" in contrib else None,
                "contrib_cvar95_moderado": _f(contrib_cvar[t]),
                "portafolio_moderado_referencia": {
                    "vol_anual": _f(port_ret.std() * np.sqrt(TD)),
                    "var95_hist_1d": _f(-port_ret.quantile(0.05)),
                    "cvar95_hist_1d": _f(
                        -port_ret[port_ret <= q05].mean())},
            },
            "factores_proxy": {
                "estado": "proxy_no_fama_french_formal",
                "filas": factor_proxy_regression(
                    r, factores,
                    int(acfg.get("factor_proxy_min_obs", 252))),
                "no_disponibles": ["value", "size", "profitability",
                                   "investment", "quality", "carry",
                                   "macro_formales"],
            },
            "posicion": {
                "peso_moderado": _f(w_mod[tickers.index(t)]),
                "peso_minimo": 0.0,
                "peso_minimo_si_se_mantiene": _f(cons.get("min_weight")),
                "peso_maximo_tope": _f(cons.get(
                    "max_weight_etf" if t in etfs else "max_weight_stock")),
                "contrib_retorno_esperado": _f(
                    w_mod[tickers.index(t)] * mu[t]),
                "contrib_riesgo_por_perfil": {
                    p: _f(c[t]) for p, c in contrib.items()},
                "pesos_por_estrategia": pesos_estrategias,
                "correlaciones_top": [
                    {"ticker": x, "corr": _f(v)}
                    for x, v in top_corr.items()],
                "nota_peso_actual": "objetivo del corte; no hay cartera "
                                    "real registrada",
            },
            "contrafactual": contra[t],
        }
    rolling = rolling_monthly(prices[tickers], returns_all, volume, cfg)
    # Diagnósticos de covarianza para sección 02: correlación, espectro
    eig = np.linalg.eigvalsh(corr.values)[::-1]
    q_mp = len(tickers) / max(len(est), 1)
    espectro = {
        "eigenvalues_corr": [_f(v) for v in eig],
        "lambda_plus_mp": _f((1 + np.sqrt(q_mp)) ** 2),
        "n_activos": len(tickers), "t_obs": int(len(est)),
        "var_explicada_pc1": _f(eig[0] / eig.sum()) if eig.sum() else None,
    }
    correlacion = {
        "tickers": tickers,
        "matriz": [[_f(v) for v in fila] for fila in corr.values],
    }
    # Evaluación pronóstico de volatilidad (causal, mensual): pronóstico
    # EWMA/GARCH/histórica con ventana previa vs vol realizada siguiente
    vol_eval = _vol_forecast_eval(est)
    return {
        "universo": universo, "fecha_corte": as_of, "rf": _f(rf),
        "ventana_estimacion": {
            "desde": str(est.index.min().date()),
            "hasta": str(est.index.max().date()), "n_dias": int(len(est)),
            "anos": cfg["estimation_years"]},
        "activos": fichas, "rolling": rolling,
        "correlacion": correlacion, "espectro": espectro,
        "evaluacion_pronostico_vol": vol_eval,
    }


def _vol_forecast_eval(est: pd.DataFrame) -> dict:
    """Pronóstico de vol a 21d (histórica 252d, EWMA halflife 60) hecho
    en cada fin de mes solo con pasado, vs vol realizada de los 21 días
    siguientes. Promedio entre activos; RMSE/MAE por método. GARCH
    mensual por activo sería caro en semanal: se declara omitido."""
    idx = est.index
    meses = pd.Series(idx, index=idx).groupby(
        [idx.year, idx.month]).max().values
    pos = {d: i for i, d in enumerate(idx)}
    filas = []
    for m in meses:
        i = pos.get(pd.Timestamp(m))
        if i is None or i < TD or i + 21 >= len(idx):
            continue
        pasado = est.iloc[i - TD + 1:i + 1]
        futuro = est.iloc[i + 1:i + 22]
        realizada = futuro.std() * np.sqrt(TD)
        pron_hist = pasado.std() * np.sqrt(TD)
        pron_ewma = ewma_vols(pasado, 60)
        filas.append({
            "fecha": str(pd.Timestamp(m).date()),
            "realizada_media": _f(realizada.mean()),
            "pron_hist_media": _f(pron_hist.mean()),
            "pron_ewma_media": _f(pron_ewma.mean()),
            "rmse_hist": _f(np.sqrt(((pron_hist - realizada) ** 2).mean())),
            "rmse_ewma": _f(np.sqrt(((pron_ewma - realizada) ** 2).mean())),
        })
    if not filas:
        return {"filas": [], "nota": "sin meses evaluables"}
    return {
        "filas": filas,
        "rmse_hist_medio": _f(np.mean([f["rmse_hist"] for f in filas])),
        "rmse_ewma_medio": _f(np.mean([f["rmse_ewma"] for f in filas])),
        "nota": "causal: pronóstico fin de mes con 252d previos vs "
                "realizada 21d siguientes; promedio entre activos; "
                "GARCH no evaluado mensualmente (costo), solo nivel "
                "actual en la ficha",
    }


def contraste_activos(prices: pd.DataFrame, oos_index, rf,
                      fichas: dict | None = None,
                      referencias: dict | None = None,
                      universo: str = "combined") -> dict:
    """Contraste buy&hold por activo vs referencias (moderado/1/N/SPY).

    Cada activo se evalúa SOLO (100% en él, sin rebalanceo) sobre la
    MISMA ventana OOS del walk-forward: `oos_index` es el índice de
    reports/<corte>/oos_daily_returns.csv del universo. Los retornos
    diarios salen de adjclose (pct_change sobre el panel completo y
    luego reindex a la ventana, igual que el benchmark SPY_buy_hold
    del pipeline: el primer día usa el cierre previo a la ventana).

    Métricas con stats_eda.perf_metrics (Sharpe/Sortino en exceso
    sobre rf: serie diaria ^IRX/100 si se pasa Series, escalar anual
    si no) + CVaR95 histórico 1d sobre la ventana. Turnover = 0 por
    construcción (buy&hold): NO comparable en costos con las
    estrategias, que pagan transacción+slippage en cada rebalanceo;
    ni siquiera se cuenta el costo de la compra inicial.

    `fichas` (salida de asset_fichas["activos"]) aporta identidad,
    peso/contribución de riesgo en el moderado actual y el delta del
    contrafactual reoptimizado sin el activo (in-sample, ventana de
    estimación: otra población, se etiqueta como tal).
    `referencias`: dict ya armado por el exportador desde
    backtest_*_rolling.csv (perfil_moderado, equal_weight,
    SPY_buy_hold) con sharpe/cagr/vol/max_drawdown/turnover_anual.
    """
    ventana = pd.DatetimeIndex(oos_index)
    rets = prices.pct_change().replace([np.inf, -np.inf], np.nan) \
        .reindex(ventana)
    fichas = fichas or {}
    activos = []
    for t in prices.columns:
        r = rets[t].dropna()
        m = perf_metrics(r, rf) if len(r) >= 20 else {}
        cvar95 = None
        if len(r) >= 20:
            q05 = r.quantile(0.05)
            cvar95 = _f(-r[r <= q05].mean())
        ficha = fichas.get(t) or {}
        ident = ficha.get("identidad") or {}
        pos = ficha.get("posicion") or {}
        riesgo = ficha.get("riesgo") or {}
        contra = ficha.get("contrafactual") or {}
        base = contra.get("base_moderado") or {}
        reopt = contra.get("reoptimizado_sin_activo") or {}

        def _delta(clave):
            a, b = reopt.get(clave), base.get(clave)
            return _f(a - b) if a is not None and b is not None else None

        activos.append({
            "ticker": t,
            "nombre": ident.get("nombre"),
            "tipo": ident.get("tipo"),
            "clase_activo": ident.get("clase_activo"),
            "sector": ident.get("sector"),
            "n_obs": int(len(r)),
            "cobertura_ventana": _f(len(r) / len(ventana))
            if len(ventana) else None,
            "sharpe": _f(m.get("sharpe")),
            "cagr": _f(m.get("cagr")),
            "vol": _f(m.get("vol")),
            "max_drawdown": _f(m.get("max_drawdown")),
            "sortino": _f(m.get("sortino")),
            "calmar": _f(m.get("calmar")),
            "ret_acumulado": _f(m.get("ret_acumulado")),
            "cvar95_hist_1d": cvar95,
            "turnover_anual": 0.0,
            "peso_moderado": _f(pos.get("peso_moderado")),
            "contrib_riesgo_moderado": _f(
                riesgo.get("contrib_riesgo_moderado")),
            # Contrafactual in-sample (ventana de estimación, Sharpe
            # esperado mu/Sigma): NO es el delta OOS de arriba.
            "delta_sharpe_reopt_sin_activo_insample":
                _delta("sharpe_esperado"),
            "delta_vol_reopt_sin_activo_insample": _delta("vol_anual"),
        })
    if isinstance(rf, pd.Series):
        rf_desc = ("serie diaria ^IRX/100 (data/clean/context.csv), "
                   "último valor conocido por día (ffill causal)")
    else:
        rf_desc = f"escalar anual {float(rf):.2%} (sin serie ^IRX)"
    caveats = [
        "Buy&hold sin costos: el activo no paga rebalanceos ni la "
        "compra inicial; moderado y 1/N sí pagan transacción+"
        "slippage (10 bps por operación en la config actual) en cada "
        "rebalanceo. La comparación de turnover/costos no es simétrica.",
        "Elegir hoy el activo que ganó en esta ventana es selección "
        "retrospectiva: el máximo de decenas de activos siempre se ve "
        "bien ex post y no era identificable ex ante.",
        "Ventana pasada única (un solo camino histórico): no es "
        "predicción ni intervalo; el ranking cambia con la ventana.",
        "100% en un activo = concentración total: sin diversificación, "
        "el drawdown y la cola son los del activo solo.",
    ]
    if universo == "combined":
        caveats.append(
            "Universo combined con sesgo de supervivencia: las "
            "acciones son mega-caps/defensivas que sobrevivieron hasta "
            "el corte; las que quebraron o salieron del índice no están.")
    else:
        caveats.append(
            "Universo etf_clean elegido retrospectivamente (ETFs que "
            "existen hoy); fondos cerrados en el camino no están.")
    return {
        "universo": universo,
        "ventana": {
            "desde": str(ventana.min().date()) if len(ventana) else None,
            "hasta": str(ventana.max().date()) if len(ventana) else None,
            "n_dias": int(len(ventana)),
            "fuente": "índice de oos_daily_returns.csv del universo "
                      "(walk-forward rolling, misma ventana que las "
                      "estrategias)",
        },
        "rf_descripcion": rf_desc,
        "activos": activos,
        "referencias": referencias or {},
        "notas": [
            "Activo solo = buy&hold 100% sin rebalanceo sobre la "
            "ventana OOS; referencias = backtest rolling del corte "
            "(moderado y 1/N con costos; SPY buy&hold sin costos).",
            "peso_moderado y contrib_riesgo_moderado son del corte "
            "actual (foto de hoy), no promedios de la ventana.",
            "delta_*_reopt_sin_activo_insample: contrafactual "
            "in-sample de la ficha (reoptimizar sin el activo, Sharpe "
            "esperado en ventana de estimación); población distinta "
            "al contraste OOS, no mezclar.",
        ],
        "caveats": caveats,
    }
