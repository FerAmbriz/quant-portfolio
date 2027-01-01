"""GARCH(1,1) compartido — ÚNICA implementación del sistema (Fase 0 v3).

Antes existían dos: `covariance.garch_vols` pronosticaba con la varianza
muestral var0 en vez de la última varianza filtrada sigma2_T (error
relativo hasta 22% en SHY, auditoría v3 §3.1) y `montecarlo.fit_garch11`
filtraba bien. Ahora ambos importan de aquí.

Recursión: sigma2_t = omega + alpha*e_{t-1}^2 + beta*sigma2_{t-1},
sigma2_0 = varianza muestral de e (retornos demeaned). Pronóstico a 1 día
tras la muestra: sigma2_next = omega + alpha*e_T^2 + beta*sigma2_T con
sigma2_T la ÚLTIMA varianza filtrada (no var0).
"""
from __future__ import annotations

import numpy as np
from scipy.optimize import minimize


def filter_garch11(e: np.ndarray, omega: float, alpha: float, beta: float,
                   var0: float | None = None) -> np.ndarray:
    """Varianzas filtradas sigma2_t para cada t (sigma2_0 = var0)."""
    e = np.asarray(e, dtype=float)
    sig2 = np.empty(len(e))
    if len(e) == 0:
        return sig2
    sig2[0] = float(e.var()) if var0 is None else float(var0)
    for i in range(1, len(e)):
        sig2[i] = omega + alpha * e[i - 1] ** 2 + beta * sig2[i - 1]
    return sig2


def fit_garch11(r: np.ndarray) -> dict:
    """GARCH(1,1) MLE gaussiano sobre retornos demeaned.

    Devuelve parámetros, sigma filtrada y sigma_next (pronóstico 1 día con
    la última varianza filtrada). Si MLE falla o alpha+beta>=0.999,
    parámetros EWMA-like documentados (alpha=0.06, beta=0.94) y
    convergio=False: el llamador decide si cae a EWMA (covariance) o usa
    el fallback etiquetado (FHS en montecarlo)."""
    r = np.asarray(r, dtype=float)
    media = float(np.mean(r)) if len(r) else 0.0
    e = r - media
    var0 = float(e.var()) if len(e) else 0.0
    if var0 <= 0 or len(e) < 30:
        return {"omega": max(var0 * 1e-4, 1e-12), "alpha": 0.06, "beta": 0.94,
                "sigma": np.sqrt(filter_garch11(e, max(var0 * 1e-4, 1e-12),
                                                0.06, 0.94, var0=max(var0, 1e-12))),
                "sigma_next": float(np.sqrt(max(var0, 1e-12))),
                "convergio": False, "media": media}

    def nll(p):
        omega, alpha, beta = p
        if omega <= 0 or alpha < 0 or beta < 0 or alpha + beta >= 0.999:
            return 1e10
        sig2 = filter_garch11(e, omega, alpha, beta, var0=var0)
        return 0.5 * float(np.sum(np.log(sig2) + e ** 2 / sig2))

    res = minimize(nll, [var0 * 0.05, 0.08, 0.87], method="Nelder-Mead",
                   options={"maxiter": 600, "xatol": 1e-10, "fatol": 1e-8})
    omega, alpha, beta = (float(x) for x in res.x)
    ok = bool(res.success and omega > 0 and alpha >= 0 and beta >= 0
              and alpha + beta < 0.999)
    if not ok:  # fallback documentado, no se inventa precisión
        alpha, beta = 0.06, 0.94
        omega = var0 * (1 - alpha - beta) if alpha + beta < 1 else var0 * 0.01
        omega = max(omega, var0 * 1e-4)
    sig2 = filter_garch11(e, omega, alpha, beta, var0=var0)
    sig2_next = omega + alpha * e[-1] ** 2 + beta * sig2[-1]
    return {"omega": omega, "alpha": alpha, "beta": beta,
            "sigma": np.sqrt(sig2), "sigma_next": float(np.sqrt(sig2_next)),
            "convergio": ok, "media": media}
