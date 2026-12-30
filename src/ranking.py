"""Ranking cuantitativo de activos con categorías documentadas.

Score = 0.30 z(ret. esperado) + 0.25 z(Sharpe hist.) + 0.15 z(momentum 12-1)
        - 0.15 z(volatilidad) - 0.15 z(|max drawdown|)
Categorías por reglas explícitas sobre métricas, no por retorno pasado solo.
"""
from __future__ import annotations

import numpy as np
import pandas as pd


def _z(s: pd.Series) -> pd.Series:
    return (s - s.mean()) / (s.std() or 1)


def rank_assets(eda: pd.DataFrame, mu: pd.Series, returns: pd.DataFrame,
                corr_to_port: pd.Series) -> pd.DataFrame:
    mom = (1 + returns.iloc[-252:-21]).prod() - 1
    df = pd.DataFrame({
        "ret_esperado": mu, "sharpe_hist": eda["sharpe"], "vol": eda["vol_anual"],
        "max_dd": eda["max_drawdown"], "momentum_12_1": mom,
        "beta_spy": eda["beta_spy"], "corr_portafolio": corr_to_port,
    })
    df["score"] = (0.30 * _z(df.ret_esperado) + 0.25 * _z(df.sharpe_hist)
                   + 0.15 * _z(df.momentum_12_1) - 0.15 * _z(df.vol)
                   - 0.15 * _z(df.max_dd.abs()))

    def categorize(r):
        if r.vol > df.vol.quantile(0.85) and r.max_dd < df.max_dd.quantile(0.15):
            return "especulativo_riesgo_alto"
        if r.beta_spy < 0.6 and r.vol < df.vol.median():
            return "defensivo"
        if r.corr_portafolio < df.corr_portafolio.quantile(0.25):
            return "diversificador"
        if r.sharpe_hist > df.sharpe_hist.quantile(0.75):
            return "buen_ajustado_por_riesgo"
        if r.ret_esperado > df.ret_esperado.quantile(0.75):
            return "alto_retorno_esperado"
        return "neutral"

    df["categoria"] = df.apply(categorize, axis=1)
    return df.sort_values("score", ascending=False)
