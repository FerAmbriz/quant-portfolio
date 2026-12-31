"""Rendimientos esperados (con shrinkage + tilt de momentum documentado)
y matrices de covarianza: muestral, Ledoit-Wolf, EWMA."""
from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.covariance import LedoitWolf

TD = 252


def expected_returns(returns: pd.DataFrame, cfg: dict | None = None,
                     rf: float = 0.04,
                     benchmark_ret: pd.Series | None = None) -> pd.Series:
    """Media anualizada encogida hacia un ancla + tilt momentum 12-1.

    Método "ancla" (default): ancla fija config (8% nominal).
    Método "capm" (opción, tarea 5): ancla_i = rf + beta_i(SPY) * prima,
    con beta estimada SOLO con la ventana de entrenamiento recibida y rf
    conocido antes del rebalanceo (lo garantiza el caller). Prima y
    shrinkage viven en config.yaml. En ambos: mu = (1-shrink)*media_hist
    + shrink*ancla + tilt momentum, clip [-2%, 16%]."""
    er = (cfg or {}).get("expected_return", {})
    shrink = float(er.get("shrink", 0.7))
    momentum_weight = float(er.get("momentum_weight", 0.02))
    mu_hist = returns.mean() * TD
    if er.get("method", "ancla") == "capm":
        bench = benchmark_ret
        if bench is None:
            if "SPY" not in returns:
                raise ValueError("Método CAPM requiere benchmark_ret (SPY) "
                                 "cuando SPY no está en el universo")
            bench = returns["SPY"]
        bench = bench.reindex(returns.index).dropna()
        train = returns.reindex(bench.index)
        var_b = bench.var()
        beta = train.apply(lambda c: np.cov(c, bench)[0, 1] / var_b) \
            if var_b > 0 else pd.Series(1.0, index=returns.columns)
        anchor = rf + beta * float(er.get("market_premium", 0.05))
    else:
        anchor = float(er.get("anchor", 0.08))
    mu = (1 - shrink) * mu_hist + shrink * anchor
    if len(returns) > TD:
        mom = (1 + returns.iloc[-TD:-21]).prod() - 1  # 12-1 meses
        z = (mom - mom.mean()) / (mom.std() or 1)
        mu = mu + (z * momentum_weight).clip(-0.04, 0.04)
    # techo/piso prudentes: medias históricas alcistas no son pronóstico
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
