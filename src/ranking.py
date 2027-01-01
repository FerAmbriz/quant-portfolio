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


# --- Fase 5: IC/ICIR cross-sectional del score (causal, OOS) --------------

def spearman_ic(scores, forward) -> float:
    """IC de Spearman entre score y retorno forward cross-sectional."""
    from scipy import stats as _stats
    a = pd.Series(np.asarray(scores, dtype=float))
    b = pd.Series(np.asarray(forward, dtype=float))
    ok = a.notna() & b.notna()
    if ok.sum() < 5 or a[ok].std() == 0 or b[ok].std() == 0:
        return np.nan
    return float(_stats.spearmanr(a[ok], b[ok]).statistic)


def _score_causal(window: pd.DataFrame, cfg: dict, rf: float) -> pd.Series:
    """Misma formula de score que rank_assets, calculada solo con la
    ventana recibida (<= fecha de senal): mu anchor8 de la ventana,
    Sharpe/vol/MaxDD de la ventana, momentum 12-1. Sin EDA completo ni
    corr con portafolio (no entra en el score)."""
    from .covariance import estimate_mu
    mu = estimate_mu(window, cfg, rf)
    ann_ret = (1 + window).prod() ** (252 / len(window)) - 1
    vol = window.std() * np.sqrt(252)
    sharpe_hist = (ann_ret - rf) / vol.replace(0, np.nan)
    curve = (1 + window).cumprod()
    max_dd = (curve / curve.cummax() - 1).min()
    mom = (1 + window.iloc[-252:-21]).prod() - 1 if len(window) > 252 \
        else pd.Series(0.0, index=window.columns)
    return (0.30 * _z(mu) + 0.25 * _z(sharpe_hist.fillna(0))
            + 0.15 * _z(mom) - 0.15 * _z(vol) - 0.15 * _z(max_dd.abs()))


def ranking_ic(returns: pd.DataFrame, tickers: list[str], cfg: dict,
               rf) -> tuple[pd.DataFrame, dict]:
    """IC mensual cross-sectional: score causal en fin de mes t (ventana
    trailing validation.ranking_ic_window dias, rf conocido antes de t)
    vs retorno forward del mes siguiente (t, t+1]. Cero look-ahead: el
    score no ve el mes forward. Resumen: IC medio/mediana, ICIR
    anualizado = media/std*sqrt(12), t = media/(std/sqrt(n_meses)).
    Descriptivo: un IC medio pequeno con t<2 no es alfa demostrada."""
    vcfg = cfg.get("validation", {}) or {}
    window = int(vcfg.get("ranking_ic_window", 756))
    rets = returns[tickers].dropna(how="any")
    # posiciones del ultimo dia habil de cada mes
    pos_mes = rets.index.to_series().groupby(
        [rets.index.year, rets.index.month]).apply(
        lambda s: rets.index.get_loc(s.iloc[-1])).tolist()
    rows = []
    for k in range(len(pos_mes) - 1):
        i, j = pos_mes[k], pos_mes[k + 1]
        if i + 1 < window:
            continue
        fecha = rets.index[i]
        if isinstance(rf, pd.Series):
            past = rf[rf.index < fecha].dropna()
            rf_t = float(past.iloc[-1]) if len(past) else \
                cfg.get("risk_free_fallback", 0.04)
        else:
            rf_t = float(rf)
        score = _score_causal(rets.iloc[i + 1 - window:i + 1], cfg, rf_t)
        fwd = (1 + rets.iloc[i + 1:j + 1]).prod() - 1
        ic = spearman_ic(score.values, fwd.reindex(score.index).values)
        if np.isfinite(ic):
            rows.append({"fecha": fecha, "ic_spearman": ic,
                         "n_activos": len(tickers)})
    df = pd.DataFrame(rows)
    if len(df) < 12:
        return df, {"n_meses": len(df), "error": "meses insuficientes"}
    ic = df["ic_spearman"]
    resumen = {
        "n_meses": int(len(df)),
        "desde": str(df["fecha"].min().date()),
        "hasta": str(df["fecha"].max().date()),
        "ventana_score_dias": window,
        "ic_media": float(ic.mean()), "ic_mediana": float(ic.median()),
        "ic_std": float(ic.std(ddof=1)),
        "icir_anualizado": float(ic.mean() / ic.std(ddof=1) * np.sqrt(12)),
        "t_stat": float(ic.mean() / (ic.std(ddof=1) / np.sqrt(len(ic)))),
        "pct_meses_ic_positivo": float((ic > 0).mean()),
    }
    return df, resumen
