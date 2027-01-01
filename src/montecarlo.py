"""Monte Carlo a nivel portafolio (con SPY conjunto para prob. de superar).

Métodos: normal multivariada (bivariada portafolio/SPY), t-Student
multivariada (colas pesadas, df estimado por kurtosis acotado 4-30),
block bootstrap histórico pareado (bloques de 10 días, preserva dependencia
temporal y colas reales) y —v2 fase 5— FHS (filtered historical
simulation): residuos estandarizados z de un GARCH(1,1)/EWMA por serie,
block bootstrap pareado de z y reconstruccion con volatilidad dinamica
sigma_t que evoluciona con los shocks simulados. Todos usan el MISMO
retorno esperado (portafolio y SPY): bootstrap y FHS se recentran a ese
mu para no heredar la media del periodo histórico.

Fase 0 v3 (auditoría §3.3): también comparten la VOLATILIDAD del
portafolio (antes normal/t usaban la vol del modelo y bootstrap/FHS la
histórica: parte de la diferencia entre métodos era diferencia de vol).
Con validation.mc_align_vol_model=true (default): bootstrap escala las
desviaciones del portafolio a la vol del modelo (SPY queda en su vol
histórica, como en normal/t; la correlación se preserva por escala
diagonal) y FHS escala omega/sigma_next para que su vol INCONDICIONAL
sea la del modelo, preservando el ratio condicional sigma_next/
incondicional (si hoy hay estrés, arranca alto y revierte). Cada fila
reporta vol_portafolio_anual_objetivo y la base de vol del método, más
IC95 de Monte Carlo (binomial para prob. de pérdida; estadístico de
orden para p5/mediana). 50,000 trayectorias, semilla fija.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from .garch import fit_garch11  # noqa: F401  (re-export: única impl.)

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
    # IC95 de Monte Carlo (Fase 0 v3): error de simulación, no de modelo.
    n = len(paths_ret)
    se_p = float(np.sqrt(out["prob_perdida"] * (1 - out["prob_perdida"]) / n))
    out["prob_perdida_se"] = se_p
    out["prob_perdida_ic95_lo"] = float(max(0.0, out["prob_perdida"] - 1.96 * se_p))
    out["prob_perdida_ic95_hi"] = float(min(1.0, out["prob_perdida"] + 1.96 * se_p))
    for q, nombre in ((0.05, "p5"), (0.50, "p50")):
        delta = 1.96 * np.sqrt(q * (1 - q) / n)  # rango binomial del cuantil
        lo = float(np.percentile(paths_ret, max(q - delta, 0.0) * 100))
        hi = float(np.percentile(paths_ret, min(q + delta, 1.0) * 100))
        out[f"{nombre}_ic95_lo"], out[f"{nombre}_ic95_hi"] = lo, hi
        out[f"{nombre}_se"] = float((hi - lo) / (2 * 1.96))
    out["n_trayectorias"] = int(n)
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
    align = bool((cfg.get("validation", {}) or {}).get(
        "mc_align_vol_model", True))
    hist = _recenter(both.values, mu_d)
    vol_hist_port = float(both.iloc[:, 0].std(ddof=1) * np.sqrt(252))
    escala_boot = float(vol_ann / vol_hist_port) if align and vol_hist_port > 0 else 1.0
    if escala_boot != 1.0:
        # escalar solo desviaciones del portafolio: mu intacto, SPY intacto,
        # correlación preservada (escala diagonal positiva)
        hist = hist.copy()
        hist[:, 0] = mu_d[0] + (hist[:, 0] - mu_d[0]) * escala_boot
        hist = np.maximum(hist, -0.999)
    block = cfg["mc_block_days"]
    n_blocks = int(np.ceil(max_days / block))
    starts = rng.integers(0, len(hist) - block, size=(n, n_blocks))
    idx = (starts[:, :, None] + np.arange(block)).reshape(n, -1)[:, :max_days]
    cum_b = np.cumprod(1 + hist[idx], axis=1) - 1
    # --- FHS GARCH/EWMA (fase 5): mismo mu_d, vol dinamica ---
    draws_fhs, fhs_info = fhs_daily_paths(
        both.iloc[:, 0], both.iloc[:, 1], mu_d, cfg, rng, n, max_days,
        vol_objetivo_diaria_port=(vol_ann / np.sqrt(252)) if align else None)
    cum_fhs = np.cumprod(1 + draws_fhs, axis=1) - 1
    base_vol = {
        "normal": "modelo (escalada)",
        "t_student": "modelo (escalada)",
        "block_bootstrap": "modelo (desviaciones escaladas)" if align
                           else "historica (sin escalar)",
        "fhs_garch": "modelo incondicional (condicional arranca en "
                     "sigma_next escalada)" if align
                     else "historica/condicional GARCH (sin escalar)",
    }
    for method, cum_all in [("normal", cum), ("t_student", cum_t),
                            ("block_bootstrap", cum_b),
                            ("fhs_garch", cum_fhs)]:
        for hname, days in HORIZONS.items():
            s = _summarize(cum_all[:, days - 1, 0], cum_all[:, days - 1, 1], capital)
            rows.append({"metodo": method, "horizonte": hname, **s,
                         "vol_portafolio_anual_objetivo": float(vol_ann),
                         "vol_historica_portafolio_anual": vol_hist_port,
                         "base_vol": base_vol[method]})
    df = pd.DataFrame(rows)
    df.attrs["df_t"] = df_t
    df.attrs["fhs"] = fhs_info
    df.attrs["mc_align_vol_model"] = align
    df.attrs["escala_bootstrap_vol"] = escala_boot
    return df


# --- Fase 5: FHS (filtered historical simulation) -------------------------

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
                    max_days: int,
                    vol_objetivo_diaria_port: float | None = None,
                    ) -> tuple[np.ndarray, dict]:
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
    omega = np.array([f["omega"] for f in filtros], dtype=float)
    alpha = np.array([f["alpha"] for f in filtros], dtype=float)
    beta = np.array([f["beta"] for f in filtros], dtype=float)
    sigma_next = np.array([f["sigma_next"] for f in filtros], dtype=float)
    # Fase 0 v3: alinear vol incondicional del portafolio a la del modelo
    # escalando omega y sigma_next por s^2/s (alpha/beta intactos: la
    # trayectoria sigma_t escala exactamente por s, ratio condicional
    # sigma_next/incondicional preservado). SPY sin escalar.
    escala_vol = 1.0
    vol_inc_antes = None
    if vol_objetivo_diaria_port:
        f0 = filtros[0]
        if f0["omega"] > 0 and f0["alpha"] + f0["beta"] < 0.999:
            vol_inc_antes = float(np.sqrt(
                f0["omega"] / (1 - f0["alpha"] - f0["beta"])))
        else:  # EWMA: incondicional no definida; referencia = std histórica
            vol_inc_antes = float(both.iloc[:, 0].std(ddof=1))
        if vol_inc_antes > 0:
            escala_vol = float(vol_objetivo_diaria_port / vol_inc_antes)
            omega[0] *= escala_vol ** 2
            sigma_next[0] *= escala_vol
    sig2 = np.tile(sigma_next ** 2, (n, 1))
    draws = np.empty((n, max_days, 2))
    for t in range(max_days):
        shock = np.sqrt(sig2) * z_sim[:, t, :]
        draws[:, t, :] = mu_d + shock
        sig2 = omega + alpha * shock ** 2 + beta * sig2
    info = {f"fhs_{k}": [float(f[k]) for f in filtros]
            for k in ("omega", "alpha", "beta", "sigma_next")}
    info["fhs_escala_vol_portafolio"] = escala_vol
    info["fhs_vol_incondicional_antes_anual"] = (
        vol_inc_antes * np.sqrt(252) if vol_inc_antes else None)
    info["fhs_sigma_next_escalada_anual"] = float(sigma_next[0] * np.sqrt(252))
    info["fhs_metodo"] = vcfg.get("fhs_method", "garch")
    info["fhs_convergio"] = [bool(f["convergio"]) for f in filtros]
    return np.maximum(draws, -0.999), info
