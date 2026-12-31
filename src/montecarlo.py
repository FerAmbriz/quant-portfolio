"""Monte Carlo a nivel portafolio (con SPY conjunto para prob. de superar).

Métodos: normal multivariada (bivariada portafolio/SPY), t-Student
multivariada (colas pesadas, df estimado por kurtosis acotado 4-30) y
block bootstrap histórico pareado (bloques de 10 días, preserva dependencia
temporal y colas reales). Los tres métodos usan el MISMO retorno esperado
(portafolio y SPY): el bootstrap se recentra a ese mu para no heredar la
media del periodo histórico (antes el bootstrap era optimista por el
quinquenio alcista). 50,000 trayectorias, semilla fija.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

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
    for method, cum_all in [("normal", cum), ("t_student", cum_t),
                            ("block_bootstrap", cum_b)]:
        for hname, days in HORIZONS.items():
            s = _summarize(cum_all[:, days - 1, 0], cum_all[:, days - 1, 1], capital)
            rows.append({"metodo": method, "horizonte": hname, **s})
    df = pd.DataFrame(rows)
    df.attrs["df_t"] = df_t
    return df
