"""Reporte semanal en markdown (secciones A-H v1 + I validación v2)."""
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
                 universe_mode="combined", validacion=None) -> str:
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
    L.append(f"Monte Carlo (block bootstrap recentrado al mismo mu Y misma "
             f"vol del modelo que normal/t —Fase 0 v3—, 12 meses): mediana "
             f"{pct(mc12.p50)}, p5 {pct(mc12.p5)} "
             f"(IC95 MC [{pct(mc12.get('p5_ic95_lo'))}, "
             f"{pct(mc12.get('p5_ic95_hi'))}]), p95 {pct(mc12.p95)}, "
             f"probabilidad de pérdida {pct(mc12.prob_perdida)} "
             f"±{pct(1.96 * (mc12.get('prob_perdida_se') or 0), 2)} (IC95 MC), "
             f"de superar a SPY {pct(mc12.prob_superar_spy)}.")

    L.append("\n## B. Portafolio recomendado por perfil (modelo, no asesoría)")
    L.append(table(alloc[alloc.peso > 0.003],
                   pct_cols=("peso", "ret_esperado", "vol", "contrib_riesgo")))
    L.append("\n### Comparación de optimizadores y perfiles")
    L.append(table(stats_df, pct_cols=("ret_esperado_anual", "vol_anual")))
    L.append("\n![Pesos](charts/weights.png)")

    L.append("\n## C. Rendimientos proyectados (Monte Carlo, 50,000 trayectorias)")
    L.append("Escenarios: p5 ≈ pesimista, p50 = base (mediana), p95 ≈ optimista. "
             "Son percentiles estadísticos, no límites garantizados.")
    cols_mc = [c for c in ["p5", "p5_ic95_lo", "p5_ic95_hi", "p25", "p50",
                           "p50_ic95_lo", "p50_ic95_hi", "p75", "p95",
                           "prob_perdida", "prob_perdida_ic95_lo",
                           "prob_perdida_ic95_hi", "prob_superar_spy",
                           "var95", "cvar95", "mediana_usd",
                           "vol_portafolio_anual_objetivo", "base_vol"]
               if c in mc.columns]
    mc_show = mc.set_index(["metodo", "horizonte"])[cols_mc]
    L.append(table(mc_show, pct_cols=tuple(
        c for c in cols_mc if c not in ("mediana_usd", "base_vol"))))
    L.append("IC95 MC = incertidumbre de simulación con 50,000 trayectorias "
             "(binomial para prob. de pérdida, estadístico de orden para "
             "p5/mediana), no incertidumbre del modelo. Base de vol por "
             "método en `base_vol`: desde Fase 0 v3 los cuatro métodos "
             "comparten mu y vol del portafolio (bootstrap escala "
             "desviaciones; FHS escala su vol incondicional y arranca en "
             "sigma_next condicional escalada).")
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
    L.append(f"Cuatro métodos: normal multivariada, t-Student multivariada "
             f"(df≈{run_meta.get('mc_df_t', float('nan')):.1f} estimado por kurtosis), "
             "block bootstrap pareado (bloques de 10 días) y FHS (residuos "
             "estandarizados GARCH(1,1) remuestreados en bloques con "
             "volatilidad dinámica, fase 5), todos recentrados al mismo "
             "retorno esperado (portafolio y SPY) y —Fase 0 v3— a la misma "
             "volatilidad del portafolio (la del modelo; antes bootstrap/"
             "FHS usaban la vol histórica y la comparación entre métodos "
             "se confundía con diferencia de vol): solo difiere la forma/"
             "dinámica, no la media ni la vol incondicional. La t, el "
             "bootstrap y FHS capturan "
             "colas y clustering que la normal ignora; compara sus p5 y "
             "prob. de pérdida.")

    L.append("\n## F. Validación de modelos (walk-forward fuera de muestra)")
    if bt:
        for key, summ in bt.items():
            L.append(f"\n### {key} (rebalanceo mensual, costos "
                     f"{cfg['transaction_cost_bps']+cfg['slippage_bps']} bps "
                     f"sobre nocional Σ|Δw|; turnover = UNA VÍA "
                     f"(1/2)Σ|Δw| mensual ×12)")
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

    if validacion:
        L.append("\n## I. Validación v2 (fase 5): DSR, costos, VaR, EVT, factores, IC")
        L.append("Veredictos de ablación v2 completos en "
                 "`reports/ablation_v2.md`: 1/N sigue ganando en Sharpe en "
                 "ambos universos y ningún default de complejidad se adoptó "
                 "sin evidencia OOS (BL/cvxpy/HMM quedan como opciones; "
                 "cvxpy gamma_turnover=0.02 y NCO son candidatos).")
        if validacion.get("dsr"):
            dsr_df = pd.DataFrame(validacion["dsr"]).set_index("estrategia")
            cols = [c for c in ["sharpe_anual", "sr0_anual", "dsr",
                                "dsr_legacy", "sr0_legacy_anual", "psr_vs_0",
                                "skew", "kurtosis_exceso", "dsr_n35",
                                "dsr_n300"] if c in dsr_df.columns]
            L.append(f"\n### Deflated Sharpe Ratio honesto "
                     f"(N={validacion.get('dsr_trials')} ensayos del registro "
                     f"de experimentos; legacy N="
                     f"{validacion.get('dsr_trials_legacy', 35)} al lado)")
            L.append(table(dsr_df[cols]))
            L.append("Corrección Fase 0 v3: el N=35 anterior era de memoria "
                     "y omitía sleeves, ventana expanding, PR B CAPM y "
                     "rejillas completas; V venía de otra población. Ahora "
                     "N y V salen de `reports/experiment_registry.jsonl` "
                     "(configuraciones distintas evaluadas OOS; cota "
                     "inferior: la exploración pre-registro no está). "
                     "`dsr_legacy` reproduce el número anterior para "
                     "comparar antes/después. DSR = prob. de que el Sharpe "
                     "verdadero supere el máximo esperado por azar tras N "
                     "ensayos (SR0). <0.95 no es concluyente tras selección "
                     "múltiple; no corrige sesgo de supervivencia. Con el "
                     "conteo honesto ningún DSR llega a 0.95 en ningún "
                     "universo: la evidencia ajustada por selección es más "
                     "débil de lo publicado antes.")
        av = validacion.get("validacion_avanzada") or {}
        if av.get("pbo_cscv"):
            pbo = av["pbo_cscv"]
            L.append("\n### Validación avanzada v3 Fase V (experimental, "
                     "diagnóstico): PBO/CPCV/purged/nested")
            L.append(f"PBO/CSCV = {pbo['pbo']:.3f} sobre "
                     f"{pbo['n_estrategias']} estrategias, "
                     f"{pbo['n_combinaciones']} combinaciones IS/OOS "
                     f"(S={pbo['n_bloques']} bloques): probabilidad de que "
                     "la mejor estrategia de una mitad quede bajo la "
                     "mediana en la otra. Sharpe medio de la elegida "
                     f"{pbo['sharpe_is_elegida_media']:.2f} IS -> "
                     f"{pbo['sharpe_oos_elegida_media']:.2f} OOS; pendiente "
                     "de degradación "
                     f"{pbo['degradacion_pendiente_oos_sobre_is']:.2f}. "
                     "PBO alto = la selección entre estrategias no "
                     "predice fuera de la mitad usada para elegir; es "
                     "condicional al conjunto y la trayectoria "
                     "realizados, no una probabilidad calibrada de "
                     "fracaso futuro.")
            if av.get("cpcv"):
                L.append(f"CPCV: {av['cpcv']['n_splits']} splits, "
                         f"{av['cpcv']['n_caminos']} caminos; purged CV: "
                         f"{av['purged_cv']['n_splits']} folds con embargo. "
                         "Miden estabilidad entre particiones; NO "
                         "sustituyen el walk-forward cronológico causal.")
            nest = av.get("nested_tau_perfil_moderado") or {}
            if nest:
                filas = {"nested_seleccion_tau": nest["nested"],
                         **{f"fijo_{k}": v for k, v in nest["fijas"].items()},
                         "oraculo_expost_inalcanzable":
                             nest["oraculo_expost_inalcanzable"]}
                ndf = pd.DataFrame(filas).T
                L.append("\nNested walk-forward de tau (perfil moderado; "
                         "selección solo con años anteriores al fold "
                         "externo; oráculo = mejor ex-post por año, "
                         "inalcanzable):")
                L.append(table(ndf[["sharpe", "cagr", "vol",
                                     "max_drawdown"]],
                               pct_cols=("cagr", "vol", "max_drawdown")))
                L.append("Frecuencia de selección inner: "
                         + ", ".join(f"{k} {v:.0%}" for k, v in
                                     nest["frecuencia_seleccion"].items())
                         + ". Si nested no supera al tau fijo adoptado, "
                         "la selección adaptativa no aporta evidencia "
                         "para cambiar el default.")
        if validacion.get("fallos_estrategias"):
            L.append("\n### Estrategias fallidas en el walk-forward "
                     "(registradas, no abortaron la corrida)")
            for nombre, f in validacion["fallos_estrategias"].items():
                L.append(f"- {nombre}: desde {f['fecha']} — {f['motivo']}")
        if validacion.get("breakeven_vs_ew"):
            be_df = pd.DataFrame(validacion["breakeven_vs_ew"]).T
            pesos = pd.DataFrame(validacion.get("pesos_oos_resumen", {})).T
            if len(pesos):
                be_df["turnover_anual"] = pesos["turnover_anual"]
                be_df["pct_sin_operar"] = pesos["pct_rebalanceos_sin_operar"]
            L.append("\n### Turnover anualizado UNA VÍA ((1/2)Σ|Δw| mensual "
                     "×12) y costo breakeven vs 1/N (bps/nocional Σ|Δw|)")
            L.append(table(be_df[[c for c in ["turnover_anual", "pct_sin_operar",
                                              "breakeven_bps_vs_ew",
                                              "sharpe_bruto"] if c in be_df]]))
            L.append("Turnover una vía: los valores publicados siempre "
                     "fueron (1/2)Σ|Δw| anual, aunque la ablación v2 los "
                     "declaraba Σ|Δw| (corrección de etiqueta Fase 0 v3, "
                     "valores sin cambio; Σ|Δw| anual = 2× turnover). "
                     "Breakeven negativo = ni a costo cero alcanza a 1/N en "
                     "Sharpe (requeriría subsidio). Series de pesos OOS por "
                     "estrategia en `weights_oos/`.")
        if validacion.get("stationary_vs_ew"):
            st_df = pd.DataFrame(validacion["stationary_vs_ew"]).set_index("estrategia")
            L.append("\n### IC95 ΔSharpe vs 1/N: bootstrap estacionario (Politis-Romano)")
            L.append(table(st_df))
        if validacion.get("var_backtest_oos_moderado"):
            vb = pd.DataFrame(validacion["var_backtest_oos_moderado"])
            L.append("\n### Backtest de VaR causal (Kupiec / Christoffersen, OOS moderado)")
            L.append(table(vb[["metodo", "nivel", "n_pronosticos", "excepciones",
                               "excepciones_esperadas", "tasa_excepciones",
                               "kupiec_p", "christoffersen_p_ind",
                               "cobertura_condicional_p"]],
                           pct_cols=("tasa_excepciones",)))
            L.append("Pronóstico de cada día solo con la ventana previa "
                     "(sin look-ahead). p<0.05 rechaza cobertura/independencia.")
        evt = validacion.get("evt_pot_ventana_moderado") or {}
        if evt and "var99_evt_1d" in evt:
            L.append(f"\n### EVT POT-GPD (ventana actual, moderado): umbral "
                     f"{pct(evt['umbral_perdida'],2)} (p{evt['percentil_umbral']*100:.0f}), "
                     f"{evt['n_excedencias']} excedencias, xi={evt['xi_forma']:.3f}, "
                     f"beta={evt['beta_escala']:.4f}; VaR99 EVT "
                     f"{pct(evt['var99_evt_1d'],2)} / CVaR99 EVT "
                     f"{pct(evt['cvar99_evt_1d'],2)} vs histórico "
                     f"{pct(evt['var99_hist_1d'],2)}/{pct(evt['cvar99_hist_1d'],2)}.")
        fac = (validacion.get("factores_por_perfil") or {}).get(
            cfg["profile_default"])
        if fac:
            fac_df = pd.DataFrame(fac["factores"]).T
            L.append(f"\n### Atribución por factores (perfil actual, descriptiva; "
                     f"R²={fac['r2']:.2f}, alfa anual {pct(fac['alfa_anual'])})")
            L.append(table(fac_df, pct_cols=("share_varianza",)))
            L.append("Shares de varianza firmados (beta·Cov(f,r_p)/Var(r_p)); "
                     "suman R², residuo idiosincrásico 1−R². Proxies: SPY, "
                     "IEF/TLT, DBC/XLE, XLP/XLU. Pesos actuales sobre la "
                     "ventana: no es atribución OOS.")
        ic = validacion.get("ranking_ic") or {}
        if ic.get("n_meses"):
            L.append(f"\n### IC/ICIR del ranking (cross-sectional mensual, causal): "
                     f"IC medio {ic['ic_media']:.3f}, mediana {ic['ic_mediana']:.3f}, "
                     f"ICIR anualizado {ic['icir_anualizado']:.2f}, t={ic['t_stat']:.2f}, "
                     f"{ic['n_meses']} meses ({ic['desde']}..{ic['hasta']}), "
                     f"{pct(ic['pct_meses_ic_positivo'],0)} meses IC>0. "
                     "Score de fin de mes vs retorno del mes siguiente, sin "
                     "look-ahead; descriptivo, no alfa demostrada si t<2.")

    L.append("\n## Apéndice: diagnóstico de covarianza y EDA")
    L.append(table(diag))
    nonnormal = int((eda.jb_p < 0.05).sum())
    L.append(f"\nJarque-Bera rechaza normalidad en {nonnormal}/{len(eda)} activos "
             "(p<0.05): las colas pesadas son la norma, de ahí t-Student y bootstrap. "
             "Tabla EDA completa en `eda.csv`.")
    L.append("\n## Limitaciones (v2)")
    L.append("- Rendimiento esperado = media histórica encogida + tilt momentum "
             "(default v1; Black-Litterman ablacionado sin adopción); es el "
             "insumo más frágil del sistema.\n"
             "- Factores = proxies ETF (no Fama-French); GARCH univariado en "
             "FHS/híbridos (sin DCC); HMM de régimen con etiquetas frágiles "
             "calma/transición y defaults apagados tras ablación.\n"
             "- Una sola trayectoria histórica OOS; DSR corrige selección "
             "múltiple, no sesgo de supervivencia ni régimen futuro.\n"
             "- Datos Yahoo gratuitos, sin validación cruzada con segunda fuente.\n"
             "- Sin impuestos ni restricciones de bróker; costos simplificados.\n"
             "- Sesgo de supervivencia y doble exposición SPY/QQQ ↔ mega-caps "
             "en combined; etf_clean lo evita pero sus 18 ETFs también se "
             "eligieron con retrospectiva.")
    return "\n".join(L)
