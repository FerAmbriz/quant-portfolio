"""Monte Carlo a nivel portafolio (con SPY conjunto para prob. de superar).

Métodos: normal multivariada (bivariada portafolio/SPY), t-Student
multivariada (colas pesadas, df estimado por kurtosis acotado 4-30),
block bootstrap histórico pareado (bloques de 10 días, preserva dependencia
temporal y colas reales) y —v2 fase 5— FHS (filtered historical
simulation): residuos estandarizados z de un GARCH(1,1)/EWMA por serie,
block bootstrap pareado de z y reconstruccion con volatilidad dinamica
sigma_t que evoluciona con los shocks simulados. Todos usan el MISMO
retorno esperado (portafolio y SPY): bootstrap y FHS se recentran a ese
mu para no heredar la media del periodo histórico. 50,000 trayectorias,
semilla fija.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.optimize import minimize

HORIZONS = {"1_mes": 21, "3_meses": 63, "6_meses": 126, "12_meses": 252}
PCTS = [5, 10, 25, 50, 75, 90, 95]


def _summarize(paths_ret: np.ndarray, spy_ret: np.ndarray, capital: float) -> dict:
    out = {f"p{p}": float(np.percentile(paths_ret, p)) for p in PCTS}
    out["media"] = float(paths_ret.mean())
    out["prob_perdida"] = float((paths_ret < 0).mean())
    out["prob_superar_spy"] = float((paths_ret > spy_ret).mean())
    for lv in (95, 99):
        q = np.percentile(paths_ret, 100 - lv)
        out[f"var{lv}"] = float(-q)
        out[f"cvar{lv}"] = float(-paths_ret[paths_ret <= q].mean())
    out["mediana_usd"] = float(capital * (1 + out["p50"]))
    out["p5_usd"] = float(capital * (1 + out["p5"]))
    out["p95_usd"] = float(capital * (1 + out["p95"]))
    return out


def _recenter(hist: np.ndarray, mu_d: np.ndarray) -> np.ndarray:
    """Desplaza la historia para que su media diaria sea mu_d (por columna),
    preservando forma, dependencia y colas. Piso -99.9% por cordura."""
    return np.maximum(hist - hist.mean(axis=0) + mu_d, -0.999)


def simulate(port_hist: pd.Series, spy_hist: pd.Series, mu_ann: float,
             vol_ann: float, cfg: dict,
             spy_mu_ann: float | None = None) -> pd.DataFrame:
    """spy_mu_ann: retorno esperado anual de SPY común a los tres métodos;
    por defecto la media histórica de SPY (documentado en el reporte)."""
    rng = np.random.default_rng(cfg["seed"])
    n = cfg["mc_paths"]
    capital = cfg["capital_usd"]
    both = pd.concat([port_hist, spy_hist], axis=1).dropna()
    spy_mu = both.iloc[:, 1].mean() * 252 if spy_mu_ann is None else spy_mu_ann
    mu_d = np.array([mu_ann / 252, spy_mu / 252])
    cov_d = np.cov(both.values.T)
    # escalar varianza del portafolio a la vol estimada por el modelo
    scale = (vol_ann / np.sqrt(252)) / np.sqrt(cov_d[0, 0])
    cov_d[0, 0] *= scale ** 2
    cov_d[0, 1] *= scale
    cov_d[1, 0] *= scale
    kurt = float(port_hist.kurtosis())
    df_t = float(np.clip(4 + 6 / max(kurt, 0.2), 4, 30)) if kurt > 0 else 30.0
    rows = []
    max_days = max(HORIZONS.values())
    # --- normal ---
    draws = rng.multivariate_normal(mu_d, cov_d, size=(n, max_days))
    cum = np.cumprod(1 + draws, axis=1) - 1
    # --- t-Student (escala ajustada para igualar covarianza) ---
    chol = np.linalg.cholesky(cov_d * (df_t - 2) / df_t)
    z = rng.standard_normal((n, max_days, 2))
    g = rng.chisquare(df_t, size=(n, max_days, 1)) / df_t
    draws_t = mu_d + (z @ chol.T) / np.sqrt(g)
    cum_t = np.cumprod(1 + draws_t, axis=1) - 1
    # --- block bootstrap pareado ---
    hist = _recenter(both.values, mu_d)
    block = cfg["mc_block_days"]
    n_blocks = int(np.ceil(max_days / block))
    starts = rng.integers(0, len(hist) - block, size=(n, n_blocks))
    idx = (starts[:, :, None] + np.arange(block)).reshape(n, -1)[:, :max_days]
    cum_b = np.cumprod(1 + hist[idx], axis=1) - 1
    # --- FHS GARCH/EWMA (fase 5): mismo mu_d, vol dinamica ---
    draws_fhs, fhs_info = fhs_daily_paths(
        both.iloc[:, 0], both.iloc[:, 1], mu_d, cfg, rng, n, max_days)
    cum_fhs = np.cumprod(1 + draws_fhs, axis=1) - 1
    for method, cum_all in [("normal", cum), ("t_student", cum_t),
                            ("block_bootstrap", cum_b),
                            ("fhs_garch", cum_fhs)]:
        for hname, days in HORIZONS.items():
            s = _summarize(cum_all[:, days - 1, 0], cum_all[:, days - 1, 1], capital)
            rows.append({"metodo": method, "horizonte": hname, **s})
    df = pd.DataFrame(rows)
    df.attrs["df_t"] = df_t
    df.attrs["fhs"] = fhs_info
    return df


# --- Fase 5: FHS (filtered historical simulation) -------------------------

def fit_garch11(r: np.ndarray) -> dict:
    """GARCH(1,1) MLE gaussiano sobre retornos demeaned.
    sigma2_t = omega + alpha e_{t-1}^2 + beta sigma2_{t-1}, con
    sigma2_0 = varianza muestral. Devuelve parametros, sigma filtrada
    (pronostico para cada t con pasado < t... sigma_t usa e_{t-1}) y
    sigma_next (pronostico a 1 dia tras la muestra). Si MLE falla,
    parametros EWMA-like documentados (alpha=0.06, beta=0.94)."""
    e = np.asarray(r, dtype=float)
    e = e - e.mean()
    var0 = float(e.var())

    def filtrar(omega, alpha, beta):
        sig2 = np.empty(len(e))
        sig2[0] = var0
        for i in range(1, len(e)):
            sig2[i] = omega + alpha * e[i - 1] ** 2 + beta * sig2[i - 1]
        return sig2

    def nll(p):
        omega, alpha, beta = p
        if omega <= 0 or alpha < 0 or beta < 0 or alpha + beta >= 0.999:
            return 1e10
        sig2 = filtrar(omega, alpha, beta)
        return 0.5 * float(np.sum(np.log(sig2) + e ** 2 / sig2))

    res = minimize(nll, [var0 * 0.05, 0.08, 0.87], method="Nelder-Mead",
                   options={"maxiter": 600, "xatol": 1e-10, "fatol": 1e-8})
    omega, alpha, beta = (float(x) for x in res.x)
    ok = bool(res.success and omega > 0 and alpha >= 0 and beta >= 0
              and alpha + beta < 0.999)
    if not ok:  # fallback documentado, no se inventa precision
        alpha, beta = 0.06, 0.94
        omega = var0 * (1 - alpha - beta) if alpha + beta < 1 else var0 * 0.01
        omega = max(omega, var0 * 1e-4)
    sig2 = filtrar(omega, alpha, beta)
    sig2_next = omega + alpha * e[-1] ** 2 + beta * sig2[-1]
    return {"omega": omega, "alpha": alpha, "beta": beta,
            "sigma": np.sqrt(sig2), "sigma_next": float(np.sqrt(sig2_next)),
            "convergio": ok, "media": float(np.mean(r))}


def _ewma_filter(r: np.ndarray, lam: float) -> dict:
    """Filtro EWMA RiskMetrics: sigma2_t = lam sigma2_{t-1} +
    (1-lam) e_{t-1}^2. Equivale a GARCH con omega=0, alpha=1-lam,
    beta=lam para la reconstruccion FHS."""
    e = np.asarray(r, dtype=float)
    e = e - e.mean()
    sig2 = np.empty(len(e))
    sig2[0] = e.var()
    for i in range(1, len(e)):
        sig2[i] = lam * sig2[i - 1] + (1 - lam) * e[i - 1] ** 2
    sig2_next = lam * sig2[-1] + (1 - lam) * e[-1] ** 2
    return {"omega": 0.0, "alpha": 1 - lam, "beta": lam,
            "sigma": np.sqrt(sig2), "sigma_next": float(np.sqrt(sig2_next)),
            "convergio": True, "media": float(np.mean(r))}


def fhs_daily_paths(port_hist: pd.Series, spy_hist: pd.Series,
                    mu_d: np.ndarray, cfg: dict,
                    rng: np.random.Generator, n: int,
                    max_days: int) -> tuple[np.ndarray, dict]:
    """Trayectorias diarias FHS bivariadas (portafolio, SPY).

    1) Filtro GARCH(1,1) (o EWMA, config validation.fhs_method) por
       serie -> residuos estandarizados z_t = (r_t-media)/sigma_t.
    2) z recentrados a media 0 y reescalados a varianza 1 por columna
       (el retorno simulado tendra media mu_d del modelo, no la
       historica: mismo recentrado que el block bootstrap).
    3) Block bootstrap pareado de z (bloques fhs_block_days: preserva
       dependencia cruzada y temporal de los shocks).
    4) Reconstruccion dinamica: r_t = mu_d + sigma_t z_t,
       sigma2_{t+1} = omega + alpha (sigma_t z_t)^2 + beta sigma2_t,
       arrancando en sigma_next del filtro (vol condicional al corte:
       si hoy hay estres, las trayectorias arrancan con vol alta y
       revierten segun alpha+beta)."""
    vcfg = cfg.get("validation", {}) or {}
    both = pd.concat([port_hist, spy_hist], axis=1).dropna()
    filtros, zs = [], []
    for j in range(2):
        r = both.iloc[:, j].values.astype(float)
        f = _ewma_filter(r, float(vcfg.get("fhs_ewma_lambda", 0.94))) \
            if vcfg.get("fhs_method", "garch") == "ewma" else fit_garch11(r)
        z = (r - f["media"]) / f["sigma"]
        z = (z - z.mean()) / (z.std(ddof=1) or 1.0)  # recentrar + escala
        filtros.append(f)
        zs.append(z)
    Z = np.column_stack(zs)
    block = int(vcfg.get("fhs_block_days", cfg.get("mc_block_days", 10)))
    n_blocks = int(np.ceil(max_days / block))
    starts = rng.integers(0, len(Z) - block, size=(n, n_blocks))
    idx = (starts[:, :, None] + np.arange(block)).reshape(n, -1)[:, :max_days]
    z_sim = Z[idx]                                   # (n, dias, 2)
    omega = np.array([f["omega"] for f in filtros])
    alpha = np.array([f["alpha"] for f in filtros])
    beta = np.array([f["beta"] for f in filtros])
    sig2 = np.tile(np.array([f["sigma_next"] ** 2 for f in filtros]), (n, 1))
    draws = np.empty((n, max_days, 2))
    for t in range(max_days):
        shock = np.sqrt(sig2) * z_sim[:, t, :]
        draws[:, t, :] = mu_d + shock
        sig2 = omega + alpha * shock ** 2 + beta * sig2
    info = {f"fhs_{k}": [float(f[k]) for f in filtros]
            for k in ("omega", "alpha", "beta", "sigma_next")}
    info["fhs_metodo"] = vcfg.get("fhs_method", "garch")
    info["fhs_convergio"] = [bool(f["convergio"]) for f in filtros]
    return np.maximum(draws, -0.999), info
