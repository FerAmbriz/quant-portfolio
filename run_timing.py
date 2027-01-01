#!/usr/bin/env python3
"""Etapa timing: regímenes y riesgo dinámico + validación walk-forward.

Uso: .venv/bin/python run_timing.py [--fresh]
Genera reports/<corte>/timing.md (adenda de regimenes/riesgo dinamico;
el score 0-100 queda como contexto legado),
CSVs y gráficas. Investigación educativa; no es asesoría personalizada.
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from src.data import fetch_ticker, load_universe
from src.timing import (compute_score_history, current_asset_scores,
                        quintile_forward, seasonality_monthly, validate_rules)

plt.rcParams.update({"figure.figsize": (10, 5), "axes.grid": True, "grid.alpha": 0.3})
MESES = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]


def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--fresh", action="store_true",
                    help="forzar descarga fresca de Yahoo (fallback cache)")
    args = ap.parse_args()
    max_age = 0.0 if args.fresh else 20.0
    cfg = yaml.safe_load((ROOT / "config.yaml").read_text())
    np.random.seed(cfg["seed"])
    prices, closes, context, meta = load_universe(cfg, max_age_hours=max_age)
    as_of = meta["as_of"]
    # series extra de estrés (proxies); si una falla se omite y se documenta
    dropped = []
    for t in cfg["timing"]["extra_series"]:
        try:
            context[t] = fetch_ticker(t, cfg["history_start"],
                                      max_age_hours=max_age)["close"]
        except Exception as e:  # noqa: BLE001
            dropped.append(f"{t}: {e}")
        time.sleep(0.15)
    context = context.sort_index()
    context.to_csv(ROOT / "data" / "clean" / "context.csv")
    out = ROOT / "reports" / as_of
    (out / "charts").mkdir(parents=True, exist_ok=True)
    prices = prices.loc[:as_of]
    context = context.loc[:as_of]

    hist, hmm_info, stress_sub = compute_score_history(
        prices, context, cfg, start=cfg["timing"]["score_start"])
    cur = hist.iloc[-1]
    pct_hist = float((hist["score"] <= cur["score"]).mean() * 100)
    assets = current_asset_scores(prices, cur.to_dict(), cfg)
    rules, curves = validate_rules(prices, context, hist, cfg)
    quint, ic = quintile_forward(prices, hist)
    seas = seasonality_monthly(prices["SPY"].dropna(), cfg["timing"]["seasonality_shrink_k"])
    # retornos forward 3m por régimen dominante (descriptivo, filtrado en t)
    spy_m = prices["SPY"].resample("ME").last()
    fwd3 = pd.Series([spy_m.asof(t + pd.offsets.MonthEnd(3)) / spy_m.asof(t) - 1
                      if t + pd.offsets.MonthEnd(3) <= spy_m.index[-1] else np.nan
                      for t in hist.index], index=hist.index)
    dom = hist[["p_calma", "p_transicion", "p_estres"]].idxmax(axis=1)
    regime_fwd = fwd3.groupby(dom).agg(["mean", "median", "count"])

    hist.to_csv(out / "timing_score_history.csv")
    assets.to_csv(out / "timing_asset_scores.csv", index=False)
    rules.to_csv(out / "timing_validation.csv")
    quint.to_csv(out / "timing_quintiles.csv")
    seas.to_csv(out / "timing_seasonality.csv")
    stress_sub.to_csv(out / "timing_stress_subsignals.csv")
    summary = dict(
        as_of=as_of, score=float(cur["score"]), percentil_historico=pct_hist,
        componentes={k: float(cur[k]) for k in
                     ["tendencia", "contrarian", "regimen", "estres", "estacionalidad"]},
        probs=dict(calma=float(cur["p_calma"]), transicion=float(cur["p_transicion"]),
                   estres=float(cur["p_estres"])),
        # fase 4: régimen y contexto por separado; score = legado compat
        regimen=dict(p_calma=float(cur["p_calma"]),
                     p_transicion=float(cur["p_transicion"]),
                     p_estres=float(cur["p_estres"]),
                     puntos=float(cur["regimen"]),
                     features=hmm_info.get("features"),
                     features_omitidas=hmm_info.get("features_omitidas")),
        contexto=dict(tendencia=float(cur["tendencia"]),
                      contrarian=float(cur["contrarian"]),
                      contexto=float(cur["contexto"]),
                      estres=float(cur["estres"]),
                      estacionalidad=float(cur["estacionalidad"])),
        score_legado=float(cur["score_legado"]),
        hmm=dict(mu_ann=hmm_info["mu_ann"].tolist(), vol_ann=hmm_info["vol_ann"].tolist(),
                 transicion=hmm_info["A"].tolist(), n_train=int(hmm_info["n_train"])),
        ic_spearman=ic, series_omitidas=dropped,
        data_sources=meta.get("data_sources"),
        cache_fallback_tickers=meta.get("cache_fallback_tickers"),
        top_activos=assets.head(10).to_dict("records"),
        bottom_activos=assets.tail(5).to_dict("records"),
    )
    json.dump(summary, open(out / "timing_summary.json", "w"), indent=1, default=float)

    # ------------------------------------------------------------- gráficas
    spy = prices["SPY"].dropna()
    fig, ax1 = plt.subplots()
    ax1.plot(spy.loc[hist.index[0]:].index, spy.loc[hist.index[0]:], color="#888", lw=1)
    ax1.set_ylabel("SPY (adjclose)")
    ax2 = ax1.twinx()
    ax2.plot(hist.index, hist["score"], color="#1a6", lw=1.6, label="Score")
    ax2.axhline(55, color="#c33", ls="--", lw=1)
    ax2.set_ylim(0, 100); ax2.set_ylabel("Score legado de contexto 0-100")
    ax1.set_title(f"Score legado de contexto (mensual, walk-forward) y SPY — corte {as_of}")
    fig.tight_layout(); fig.savefig(out / "charts" / "timing_score.png", dpi=130); plt.close(fig)

    fig, ax = plt.subplots()
    ax.stackplot(hist.index, hist["p_calma"], hist["p_transicion"], hist["p_estres"],
                 labels=["calma", "transición", "estrés"], alpha=0.85)
    ax.set_ylim(0, 1); ax.set_ylabel("Probabilidad filtrada")
    ax.set_title("Régimen HMM (3 estados, log-VIX + vol realizada 21d, reentrenado trimestral)")
    ax.legend(loc="upper left", fontsize=8)
    fig.tight_layout(); fig.savefig(out / "charts" / "timing_regimenes.png", dpi=130); plt.close(fig)

    fig, ax = plt.subplots()
    x = np.arange(12)
    ax.bar(x, seas["media"] * 100, color="#48c", alpha=0.8, label="media histórica")
    ax.bar(x, seas["media_encogida"] * 100, color="#123", alpha=0.9, label="encogida (prior)")
    ax.axhline(0, color="k", lw=0.8)
    ax.set_xticks(x, MESES); ax.set_ylabel("Retorno mensual SPY (%)")
    ax.set_title("Estacionalidad mensual SPY 2010-2026 (n≈17/mes: ruido probable)")
    ax.legend(fontsize=8)
    fig.tight_layout(); fig.savefig(out / "charts" / "timing_estacionalidad.png", dpi=130); plt.close(fig)

    fig, ax = plt.subplots()
    for c in curves.columns:
        ax.plot(curves.index, curves[c], lw=1.4, label=c)
    ax.set_yscale("log"); ax.set_ylabel("Capital (log, base 1)")
    ax.set_title("Validación timing vs buy&hold (costos 10 bps, exposición mensual)")
    ax.legend(fontsize=8)
    fig.tight_layout(); fig.savefig(out / "charts" / "timing_validacion.png", dpi=130); plt.close(fig)

    fig, ax = plt.subplots()
    qm = quint.xs("mean", axis=1, level=1) * 100
    qm.plot(kind="bar", ax=ax)
    ax.axhline(0, color="k", lw=0.8)
    ax.set_ylabel("Retorno forward medio SPY (%)")
    ax.set_title("Retorno forward por quintil de score (1/3/6 meses)")
    fig.tight_layout(); fig.savefig(out / "charts" / "timing_quintiles.png", dpi=130); plt.close(fig)

    comp = summary["componentes"]
    fig, ax = plt.subplots(figsize=(8, 4))
    ax.barh(list(comp.keys()), list(comp.values()), color="#1a6")
    ax.set_xlim(0, 100); ax.set_xlabel("Componente 0-100")
    ax.set_title(f"Descomposición del score actual {cur['score']:.1f} (corte {as_of})")
    fig.tight_layout(); fig.savefig(out / "charts" / "timing_componentes.png", dpi=130); plt.close(fig)

    # ------------------------------------------------------------- adenda md
    def pct(x, d=1):
        return "—" if x is None or (isinstance(x, float) and np.isnan(x)) else f"{x*100:.{d}f}%"
    bh, esc = rules.loc["buy_hold"], rules.loc["escala_score"]
    verdict = ("el timing NO aporta alfa fuera de muestra: a lo sumo recorta "
               "volatilidad/drawdown a costa de CAGR, con IC ~0 o negativo y "
               "quintiles no monótonos (Q1 rinde parecido a Q5 a 6m)")
    md = f"""# Adenda regimenes y riesgo dinamico — score legado de contexto (corte {as_of})

> Investigación educativa, no asesoría financiera personalizada. Score con
> pesos-prior documentados en `config.yaml`, no optimizados en muestra.
> Señales sin look-ahead; HMM reentrenado trimestralmente (expanding) con
> probabilidades filtradas. Series omitidas: {dropped or 'ninguna'}.

## Lectura actual
- **Score legado de contexto SPY: {cur['score']:.1f}/100** (no es senal de compra demostrada) (percentil histórico {pct_hist:.0f} desde {hist.index[0].date()}).
- Componentes: tendencia {comp['tendencia']:.0f}, contrarian {comp['contrarian']:.0f},
  régimen {comp['regimen']:.0f}, estrés macro/geo {comp['estres']:.0f},
  estacionalidad {comp['estacionalidad']:.0f}.
- Régimen HMM: calma {pct(summary['probs']['calma'])}, transición {pct(summary['probs']['transicion'])},
  estrés {pct(summary['probs']['estres'])}. Estados (μ anual / vol anual):
  {', '.join(f"{m*100:.0f}%/{v*100:.0f}%" for m, v in zip(hmm_info['mu_ann'], hmm_info['vol_ann']))}.

## Validación walk-forward ({hist.index[0].date()} → {as_of}, costos 10 bps)
{rules.round(4).to_markdown()}

**Veredicto honesto:** {verdict} (Sharpe escala {esc['sharpe']:.2f} vs buy&hold
{bh['sharpe']:.2f}; CAGR {pct(esc['cagr'])} vs {pct(bh['cagr'])}; maxDD
{pct(esc['maxdd'])} vs {pct(bh['maxdd'])}; exposición media {pct(esc['pct_invertido'],0)}).
IC de Spearman score→forward: 1m {ic['fwd_1m']:.2f}, 3m {ic['fwd_3m']:.2f}, 6m {ic['fwd_6m']:.2f}
(etiquetas solapadas en 3/6m: significancia inflada, ver limitantes).

## Quintiles de score → retorno forward SPY
{quint.round(4).to_markdown()}

## Régimen dominante → retorno forward 3m (descriptivo)
{regime_fwd.round(4).to_markdown()}

## Estacionalidad mensual (descriptiva, n≈17 por mes)
{seas.round(4).to_markdown()}

## Score por activo (top 10 / bottom 5)
{assets.head(10).round(2).to_markdown(index=False)}

{assets.tail(5).round(2).to_markdown(index=False)}

## Limitantes
- Las etiquetas de régimen HMM son inestables entre reentrenamientos y el
  número de estados (3) es una elección, no un descubrimiento.
- La estacionalidad con ~17 observaciones por mes es probablemente ruido;
  entra encogida y con peso 10% como prior débil. Múltiples pruebas:
  probamos muchas señales/reglas; alguna parecerá funcionar por azar.
- Los proxies geopolíticos son indirectos (precios, no eventos): VIX, crédito,
  oro, petróleo, dólar y curva reaccionan a todo, no solo a geopolítica.
- El timing de mercado históricamente es muy difícil; reducir exposición
  recorta drawdown pero suele costar CAGR. Pesos del score = priors.
- Una sola fuente de datos (Yahoo), costos simplificados, sin impuestos.
- El pasado no predice el futuro; ningún score garantiza rendimientos.
"""
    (out / "timing.md").write_text(md)
    print(json.dumps(summary, indent=1, default=float)[:3000])
    print(rules.round(4).to_string())
    print("IC", ic)
    print(f"OK adenda={out/'timing.md'}")


if __name__ == "__main__":
    main()
