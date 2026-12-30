"""Rendimientos esperados (con shrinkage + tilt de momentum documentado)
y matrices de covarianza: muestral, Ledoit-Wolf, EWMA."""
from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.covariance import LedoitWolf

TD = 252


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


def covariance_matrices(returns: pd.DataFrame) -> dict[str, pd.DataFrame]:
    cols = returns.columns
    sample = returns.cov() * TD
    lw = pd.DataFrame(LedoitWolf().fit(returns.values).covariance_ * TD,
                      index=cols, columns=cols)
    ewma = returns.ewm(halflife=60).cov().xs(returns.index[-1]) * TD
    ewma = ewma.reindex(index=cols, columns=cols)
    return {"muestral": sample, "ledoit_wolf": lw, "ewma": ewma}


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
