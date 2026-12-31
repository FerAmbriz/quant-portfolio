"""Reporte semanal en markdown (secciones A-H de la especificación, v1)."""
from __future__ import annotations

import numpy as np
import pandas as pd


def pct(x, d=1):
    if x is None or (isinstance(x, float) and np.isnan(x)):
        return "—"
    return f"{x*100:.{d}f}%"


def table(df: pd.DataFrame, pct_cols=(), d=2) -> str:
    df = df.copy()
    for c in df.columns:
        if c in pct_cols:
            df[c] = df[c].map(lambda v: pct(v, 1))
        elif pd.api.types.is_numeric_dtype(df[c]):
            df[c] = df[c].map(lambda v: "—" if pd.isna(v) else f"{v:.{d}f}")
    return df.to_markdown()


def build_report(cfg, out, as_of, alloc, stats_df, weights_df, risk, stress,
                 mc, ranking, bt, eda, diag, run_meta, dropped,
                 universe_mode="combined") -> str:
    L = []
    L.append(f"# Informe semanal — Sistema Cuantitativo de Portafolios "
             f"(universo {universe_mode})")
    L.append(f"\n**Corte de datos:** {as_of} · **Capital de referencia (ilustrativo):** "
             f"${cfg['capital_usd']:,} USD · **Tasa libre de riesgo:** {run_meta['rf_label']} · "
             f"**Semilla:** {cfg['seed']}")
    L.append("\n> Contenido educativo y de investigación. No es asesoría financiera "
             "personalizada ni una recomendación de compra/venta. Ningún rendimiento "
             "está garantizado; los rendimientos esperados son estimaciones de modelo "
             "con incertidumbre alta.")
    if universe_mode == "etf_clean":
        L.append("\n> Universo **etf_clean** (v2 fase 1): solo ETFs, sin "
                 "acciones individuales; no hay sesgo de supervivencia de "
             "mega-caps ni doble exposición SPY/QQQ↔acciones, pero la "
                 "elección de estos 18 ETFs también se hizo con retrospectiva.")
    if universe_mode != "etf_clean":
        L.append("\n> ⚠️ **Sesgo de supervivencia/selección:** las acciones del universo son "
             "mega-caps y defensivas conocidas *hoy*, elegidas con retrospectiva. Eso "
             "infla los backtests frente a lo que un inversionista habría elegido en el "
             "pasado. Interpreta el walk-forward como cota optimista, no como promesa. "
             "Además SPY/QQQ ya contienen a esas mega-caps: hay doble exposición, "
             "visible en las contribuciones al riesgo.")
    if dropped:
        L.append(f"\nActivos excluidos por historia incompleta en la ventana: {dropped}")

    L.append("\n## A. Resumen ejecutivo")
    top = alloc[alloc.peso > 0.01]
    L.append(f"Perfil {cfg['profile_default']}: {len(top)} posiciones >1%, "
             f"retorno esperado del modelo "
             f"{pct(stats_df.loc['perfil_'+cfg['profile_default'],'ret_esperado_anual'])} anual, "
             f"volatilidad esperada "
             f"{pct(stats_df.loc['perfil_'+cfg['profile_default'],'vol_anual'])}. "
             f"VaR histórico 95% a 1 día: {pct(risk['var95_hist_1d'],2)}; "
             f"CVaR 99%: {pct(risk['cvar99_hist_1d'],2)}.")
    mc12 = mc[(mc.horizonte == "12_meses") & (mc.metodo == "block_bootstrap")].iloc[0]
    L.append(f"Monte Carlo (block bootstrap recentrado al mismo mu que normal/t, "
             f"12 meses): mediana {pct(mc12.p50)}, "
             f"p5 {pct(mc12.p5)}, p95 {pct(mc12.p95)}, probabilidad de pérdida "
             f"{pct(mc12.prob_perdida)}, de superar a SPY {pct(mc12.prob_superar_spy)}.")

    L.append("\n## B. Portafolio recomendado por perfil (modelo, no asesoría)")
    L.append(table(alloc[alloc.peso > 0.003],
                   pct_cols=("peso", "ret_esperado", "vol", "contrib_riesgo")))
    L.append("\n### Comparación de optimizadores y perfiles")
    L.append(table(stats_df, pct_cols=("ret_esperado_anual", "vol_anual")))
    L.append("\n![Pesos](charts/weights.png)")

    L.append("\n## C. Rendimientos proyectados (Monte Carlo, 50,000 trayectorias)")
    L.append("Escenarios: p5 ≈ pesimista, p50 = base (mediana), p95 ≈ optimista. "
             "Son percentiles estadísticos, no límites garantizados.")
    mc_show = mc.set_index(["metodo", "horizonte"])[
        ["p5", "p25", "p50", "p75", "p95", "prob_perdida", "prob_superar_spy",
         "var95", "cvar95", "mediana_usd"]]
    L.append(table(mc_show, pct_cols=("p5", "p25", "p50", "p75", "p95",
                                      "prob_perdida", "prob_superar_spy",
                                      "var95", "cvar95")))
    L.append("\n![Monte Carlo](charts/montecarlo.png)")

    L.append("\n## D. Análisis de riesgo")
    L.append(f"- VaR/CVaR histórico 1d: 95% {pct(risk['var95_hist_1d'],2)}/"
             f"{pct(risk['cvar95_hist_1d'],2)} · 99% {pct(risk['var99_hist_1d'],2)}/"
             f"{pct(risk['cvar99_hist_1d'],2)}")
    L.append(f"- VaR/CVaR paramétrico (normal) 1d: 95% {pct(risk['var95_param_1d'],2)}/"
             f"{pct(risk['cvar95_param_1d'],2)} · 99% {pct(risk['var99_param_1d'],2)}/"
             f"{pct(risk['cvar99_param_1d'],2)} — subestima colas si hay kurtosis.")
    L.append(f"- Ulcer Index: {risk['ulcer_index']:.2f} · Desviación a la baja anual: "
             f"{pct(risk['downside_dev_anual'])} · Tracking error vs SPY: "
             f"{pct(risk['tracking_error_vs_spy'])} · Beta vs SPY: {risk['beta_vs_spy']:.2f}")
    L.append("\n### Estrés: pesos actuales reproducidos en crisis históricas")
    L.append(table(stress, pct_cols=("retorno_periodo", "max_drawdown", "peor_dia")))
    L.append("\n![Correlaciones](charts/correlations.png)")

    L.append("\n## E. Simulaciones Monte Carlo — método")
    L.append(f"Tres métodos: normal multivariada, t-Student multivariada "
             f"(df≈{run_meta.get('mc_df_t', float('nan')):.1f} estimado por kurtosis) y "
             "block bootstrap pareado (bloques de 10 días) recentrado al mismo "
             "retorno esperado (portafolio y SPY) que normal y t: solo difiere "
             "la forma de la distribución, no la media. La t y el bootstrap "
             "capturan colas pesadas que la normal ignora; compara sus p5.")

    L.append("\n## F. Validación de modelos (walk-forward fuera de muestra)")
    if bt:
        for key, summ in bt.items():
            L.append(f"\n### {key} (rebalanceo mensual, costos "
                     f"{cfg['transaction_cost_bps']+cfg['slippage_bps']} bps por rotación)")
            cols = [c for c in ["cagr", "vol", "sharpe", "sortino", "max_drawdown",
                                "calmar", "rotacion_mensual_media",
                                "estabilidad_pesos", "sharpe_diff_vs_ew",
                                "ic95_lo", "ic95_hi"] if c in summ.columns]
            L.append(table(summ[cols], pct_cols=("cagr", "vol", "max_drawdown",
                                                 "rotacion_mensual_media")))
        L.append("\n![Walk-forward](charts/backtest.png)")
        L.append("\nLectura honesta: compara Sharpe y drawdown contra SPY/QQQ y "
                 "equal-weight; si un optimizador no supera a lo simple fuera de "
                 "muestra, su complejidad no se justifica. Columnas IC95: "
                 "intervalo block bootstrap pareado de Sharpe − Sharpe(1/N); "
                 "si incluye 0, la diferencia no es distinguible del ruido. "
                 "Recuerda el sesgo de "
                 "supervivencia del universo de acciones.")
    else:
        L.append("Backtest omitido en esta corrida.")

    L.append("\n## G. Comparación semanal")
    L.append("Primera corrida v1: aún no hay portafolio anterior. Desde la próxima "
             "semana aquí se comparan pesos, retorno real vs esperado y desviación.")

    L.append("\n## H. Ranking de activos y clasificación")
    L.append(table(ranking.head(20),
                   pct_cols=("ret_esperado", "vol", "max_dd", "momentum_12_1")))
    L.append("\nScore documentado en `src/ranking.py`; categorías por reglas "
             "explícitas. No es una lista de compra: es insumo del optimizador.")

    L.append("\n## Apéndice: diagnóstico de covarianza y EDA")
    L.append(table(diag))
    nonnormal = int((eda.jb_p < 0.05).sum())
    L.append(f"\nJarque-Bera rechaza normalidad en {nonnormal}/{len(eda)} activos "
             "(p<0.05): las colas pesadas son la norma, de ahí t-Student y bootstrap. "
             "Tabla EDA completa en `eda.csv`.")
    L.append("\n## Limitaciones v1")
    L.append("- Rendimiento esperado = media histórica encogida + tilt momentum; "
             "es el insumo más frágil del sistema.\n"
             "- Sin factores Fama-French, GARCH/DCC ni regímenes HMM (v2).\n"
             "- Datos Yahoo gratuitos, sin validación cruzada con segunda fuente.\n"
             "- Sin impuestos ni restricciones de bróker; costos simplificados.\n"
             "- Sesgo de supervivencia y doble exposición SPY/QQQ ↔ mega-caps.")
    return "\n".join(L)
