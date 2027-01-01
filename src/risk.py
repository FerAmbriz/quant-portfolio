"""Riesgo: VaR/CVaR (histórico, paramétrico), contribuciones, estrés histórico."""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy import stats


def var_cvar_historical(port_ret: pd.Series, levels=(0.95, 0.99)) -> dict:
    out = {}
    for lv in levels:
        q = port_ret.quantile(1 - lv)
        out[f"var{int(lv*100)}_hist_1d"] = float(-q)
        out[f"cvar{int(lv*100)}_hist_1d"] = float(-port_ret[port_ret <= q].mean())
    return out


def var_cvar_parametric(mu_ann: float, vol_ann: float, levels=(0.95, 0.99)) -> dict:
    mu_d, vol_d = mu_ann / 252, vol_ann / np.sqrt(252)
    out = {}
    for lv in levels:
        z = stats.norm.ppf(lv)
        out[f"var{int(lv*100)}_param_1d"] = float(-(mu_d - z * vol_d))
        out[f"cvar{int(lv*100)}_param_1d"] = float(
            -(mu_d - vol_d * stats.norm.pdf(z) / (1 - lv)))
    return out


def risk_contributions(w: np.ndarray, cov: pd.DataFrame) -> pd.Series:
    S = cov.values
    vol = np.sqrt(w @ S @ w)
    mrc = (S @ w) / vol
    crc = w * mrc
    return pd.Series(crc / crc.sum(), index=cov.index, name="contrib_riesgo")


def ulcer_index(port_ret: pd.Series) -> float:
    curve = (1 + port_ret).cumprod()
    dd_pct = (curve / curve.cummax() - 1) * 100
    return float(np.sqrt((dd_pct ** 2).mean()))


def stress_replay(returns: pd.DataFrame, w: pd.Series,
                  windows: dict[str, tuple[str, str]]) -> pd.DataFrame:
    rows = {}
    port = returns[w.index] @ w.values
    for name, (a, b) in windows.items():
        seg = port.loc[a:b]
        if len(seg) < 5:
            continue
        curve = (1 + seg).cumprod()
        rows[name] = {
            "retorno_periodo": float(curve.iloc[-1] - 1),
            "max_drawdown": float((curve / curve.cummax() - 1).min()),
            "peor_dia": float(seg.min()), "dias": len(seg),
        }
    return pd.DataFrame(rows).T


# --- Fase 5: backtest de VaR (Kupiec/Christoffersen), EVT, factores -----

def kupiec_pof(n: int, x: int, p: float) -> dict:
    """Kupiec POF: LR de cobertura incondicional, chi2(1) bajo H0
    (tasa de excepciones = p = 1-nivel)."""
    if n <= 0:
        return {"lr": np.nan, "p_valor": np.nan}
    phat = x / n
    def _ll(prob, k):
        return (k * np.log(prob) if k > 0 else 0.0) + \
               ((n - k) * np.log(1 - prob) if n - k > 0 else 0.0)
    lr = -2 * (_ll(p, x) - _ll(phat, x)) if 0 < phat < 1 else \
        -2 * _ll(p, x)
    return {"lr": float(max(lr, 0.0)),
            "p_valor": float(1 - stats.chi2.cdf(max(lr, 0.0), 1))}


def christoffersen_independence(hits) -> dict:
    """Christoffersen: independencia de excepciones (sin agrupamiento),
    LR_ind chi2(1) sobre transiciones 0/1; cobertura condicional
    LR_cc = LR_pof + LR_ind chi2(2) se arma en var_backtest."""
    h = np.asarray(hits, dtype=int)
    n00 = int(((h[:-1] == 0) & (h[1:] == 0)).sum())
    n01 = int(((h[:-1] == 0) & (h[1:] == 1)).sum())
    n10 = int(((h[:-1] == 1) & (h[1:] == 0)).sum())
    n11 = int(((h[:-1] == 1) & (h[1:] == 1)).sum())
    def _ll(p01, p11):
        out = 0.0
        for k, p in ((n00, 1 - p01), (n01, p01), (n10, 1 - p11), (n11, p11)):
            if k > 0:
                if p <= 0:
                    return -np.inf
                out += k * np.log(p)
        return out
    p01 = n01 / (n00 + n01) if n00 + n01 else 0.0
    p11 = n11 / (n10 + n11) if n10 + n11 else 0.0
    p_pool = (n01 + n11) / max(n00 + n01 + n10 + n11, 1)
    lr = -2 * (_ll(p_pool, p_pool) - _ll(p01, p11))
    lr = float(max(lr, 0.0)) if np.isfinite(lr) else np.nan
    return {"lr_independencia": lr,
            "p_independencia": float(1 - stats.chi2.cdf(lr, 1))
            if np.isfinite(lr) else np.nan,
            "n00": n00, "n01": n01, "n10": n10, "n11": n11,
            "p_exc_tras_exc": float(p11), "p_exc_tras_no_exc": float(p01)}


def var_backtest(port_ret: pd.Series, cfg: dict) -> pd.DataFrame:
    """Backtest causal de VaR sobre retornos OOS del portafolio.

    Pronostico para el dia t solo con la ventana previa
    (validation.var_backtest_window dias, shift 1: cero look-ahead):
    historico (cuantil empirico) y parametrico normal (media/std de la
    ventana). Excepcion: r_t < -VaR_t. Kupiec POF + Christoffersen
    independencia/cobertura condicional por metodo y nivel."""
    vcfg = cfg.get("validation", {}) or {}
    window = int(vcfg.get("var_backtest_window", 756))
    levels = [float(x) for x in vcfg.get("var_levels", [0.95, 0.99])]
    r = port_ret.dropna()
    rows = []
    for lv in levels:
        p = 1 - lv
        forecasts = {
            "historico": -r.rolling(window).quantile(p).shift(1),
            "parametrico_normal": -(
                r.rolling(window).mean().shift(1)
                + stats.norm.ppf(p) * r.rolling(window).std().shift(1)),
        }
        for metodo, var_f in forecasts.items():
            df = pd.DataFrame({"r": r, "var": var_f}).dropna()
            hits = (df["r"] < -df["var"]).astype(int)
            n, x = len(df), int(hits.sum())
            kup = kupiec_pof(n, x, p)
            chr_ = christoffersen_independence(hits.values)
            lr_cc = kup["lr"] + chr_["lr_independencia"]
            rows.append({
                "metodo": metodo, "nivel": lv, "ventana_dias": window,
                "n_pronosticos": n, "excepciones": x,
                "excepciones_esperadas": n * p,
                "tasa_excepciones": x / n if n else np.nan,
                "kupiec_lr": kup["lr"], "kupiec_p": kup["p_valor"],
                "christoffersen_lr_ind": chr_["lr_independencia"],
                "christoffersen_p_ind": chr_["p_independencia"],
                "cobertura_condicional_lr": lr_cc,
                "cobertura_condicional_p": float(
                    1 - stats.chi2.cdf(lr_cc, 2)),
                "p_exc_tras_exc": chr_["p_exc_tras_exc"],
                "p_exc_tras_no_exc": chr_["p_exc_tras_no_exc"],
                "var_medio_pronosticado": float(df["var"].mean()),
            })
    return pd.DataFrame(rows)


def evt_pot_gpd(port_ret: pd.Series, cfg: dict) -> dict:
    """EVT peaks-over-threshold: GPD sobre excedencias de perdida
    L=-r sobre el umbral u (percentil validation.evt_threshold_
    percentile), MLE scipy genpareto (loc=0). VaR/CVaR al nivel
    validation.evt_level (99%):
      VaR_q = u + beta/xi [((1-q)/(1-p_u))^-xi - 1]
      CVaR_q = (VaR_q + beta - xi u)/(1-xi),  xi<1
    p_u = fraccion empirica bajo u. Diagnosticos: n, excedencias, xi,
    beta. xi>=1 => CVaR infinito (nan documentado). Compara contra el
    VaR/CVaR historico de la misma serie."""
    vcfg = cfg.get("validation", {}) or {}
    pct_u = float(vcfg.get("evt_threshold_percentile", 0.95))
    level = float(vcfg.get("evt_level", 0.99))
    losses = -port_ret.dropna().values.astype(float)
    n = len(losses)
    u = float(np.quantile(losses, pct_u))
    exc = losses[losses > u] - u
    n_exc = len(exc)
    out = {"umbral_perdida": u, "percentil_umbral": pct_u, "n": n,
           "n_excedencias": n_exc, "nivel": level}
    if n_exc < 20:
        out.update({"error": "excedencias insuficientes para GPD"})
        return out
    xi, _loc, beta = stats.genpareto.fit(exc, floc=0)
    p_u = 1 - n_exc / n
    ratio = (1 - p_u) / (1 - level)
    if abs(xi) < 1e-8:
        var_q = u + beta * np.log(ratio)
    else:
        var_q = u + beta / xi * (ratio ** xi - 1)
    cvar_q = (var_q + beta - xi * u) / (1 - xi) if xi < 1 else np.nan
    hist = var_cvar_historical(port_ret, levels=(level,))
    lv = int(level * 100)
    out.update({
        "xi_forma": float(xi), "beta_escala": float(beta),
        "exceso_medio_sobre_umbral": float(exc.mean()),
        f"var{lv}_evt_1d": float(var_q),
        f"cvar{lv}_evt_1d": float(cvar_q) if np.isfinite(cvar_q) else None,
        f"var{lv}_hist_1d": hist[f"var{lv}_hist_1d"],
        f"cvar{lv}_hist_1d": hist[f"cvar{lv}_hist_1d"],
        "nota": ("xi>=1: CVaR EVT no finito" if xi >= 1 else
                 "xi>0 cola pesada tipo Pareto" if xi > 0 else
                 "xi<=0 cola acotada/ligera segun MLE"),
    })
    return out


def factor_returns(returns: pd.DataFrame, cfg: dict) -> pd.DataFrame:
    """Factores proxy (promedio simple de tickers de config
    validation.factor_proxies): mercado equity, duracion bonos,
    commodities/energia, defensivos. Solo tickers presentes."""
    proxies = (cfg.get("validation", {}) or {}).get("factor_proxies", {})
    cols = {}
    for nombre, tickers in proxies.items():
        presentes = [t for t in tickers if t in returns.columns]
        if presentes:
            cols[nombre] = returns[presentes].mean(axis=1)
    return pd.DataFrame(cols)


def factor_attribution(port_ret: pd.Series, factors: pd.DataFrame) -> dict:
    """Atribucion por regresion OLS r_p = alfa + B f + eps (descriptiva,
    pesos actuales sobre la ventana: NO es OOS ni causal en pesos).

    Descomposicion de varianza con factores correlacionados:
    share_j = beta_j Cov(f_j, r_p)/Var(r_p); suma_j share_j = R2 y el
    residuo (idiosincratico) = 1-R2. Shares pueden ser negativos
    (cobertura, p. ej. duracion). Incluye PCA del panel de factores
    como diagnostico de concentracion factorial."""
    df = pd.concat([port_ret.rename("port"), factors], axis=1).dropna()
    y = df["port"].values
    F = df[factors.columns].values
    X = np.column_stack([np.ones(len(df)), F])
    coef, *_ = np.linalg.lstsq(X, y, rcond=None)
    alfa, betas = float(coef[0]), coef[1:]
    resid = y - X @ coef
    var_y = float(np.var(y, ddof=1))
    r2 = 1 - float(np.var(resid, ddof=1)) / var_y if var_y > 0 else np.nan
    filas = {}
    for j, nombre in enumerate(factors.columns):
        share = float(betas[j] * np.cov(F[:, j], y)[0, 1] / var_y) \
            if var_y > 0 else np.nan
        filas[nombre] = {"beta": float(betas[j]), "share_varianza": share}
    filas["idiosincratico_residuo"] = {
        "beta": np.nan, "share_varianza": float(1 - r2)}
    # PCA diagnostico del panel de factores
    Fc = F - F.mean(axis=0)
    vals = np.linalg.eigvalsh(np.cov(Fc.T)) if F.shape[1] > 1 \
        else np.array([np.var(Fc)])
    vals = np.clip(np.sort(vals)[::-1], 0, None)
    return {"alfa_diario": alfa, "alfa_anual": alfa * 252, "r2": float(r2),
            "vol_anual": float(np.sqrt(var_y * 252)), "n_dias": len(df),
            "factores": filas,
            "pca_var_explicada_cum": (np.cumsum(vals) / vals.sum()).tolist()
            if vals.sum() > 0 else []}
