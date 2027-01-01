"use client";
// Explicabilidad (fases C-G): ficha de 5 bloques por algoritmo
// (qué / fundamento / implementación real / lectura / uso) y tooltip
// técnico por variable. Nada teórico presentado como operativo: el
// estado (activo/experimental/diagnóstico/futuro) va en cada ficha.
import { useState, type ReactNode } from "react";
import { Accordion } from "./ui";

export type EstadoAlgo = "activo" | "experimental" | "diagnostico" | "futuro";
export interface Algo {
  id: string; nombre: string; estado: EstadoAlgo;
  que: string; formula: string; implementacion: string;
  lectura: string; uso: string;
}

const A = (
  id: string, nombre: string, estado: EstadoAlgo, que: string,
  formula: string, implementacion: string, lectura: string, uso: string,
): Algo => ({ id, nombre, estado, que, formula, implementacion, lectura, uso });

export const ALGORITMOS: Algo[] = [
  A("mu-anchor8", "μ anchor8 (shrinkage + momentum)", "activo",
    "Estima el retorno esperado anual sin creerse la media histórica cruda, el insumo más ruidoso de Markowitz.",
    "μ = 0.3·media_5a + 0.7·8% + clip(z_momentum12-1·2pp, ±4pp), clip final [−2%, 16%]",
    "src/covariance.py expected_returns/estimate_mu; ventana 5 años, shrinkage 0.7 y momentum_weight 0.02 en config estimation.*.",
    "Fracción anual. Valores pegados a 16% = clip activo, no señal. Es un prior conservador, no una predicción.",
    "Insumo μ de perfiles y optimizadores; su error domina el de Σ."),
  A("priors-clase", "Priors por clase de activo", "experimental",
    "Ancla μ a rf + prima por clase en vez de un 8% uniforme que distorsiona bonos.",
    "μ_prior = rf + prima_clase (equity 5pp, bonos 1pp, largos 1.5pp, oro/commodities 0.5pp) + tilt momentum, compresión tanh",
    "src/covariance.py class_priors/estimate_mu(method=class_priors); apagado por defecto tras ablación fase 2.",
    "Estimador alternativo en la ficha del activo; no se suma al anchor8.",
    "Comparación en ablación; no alimenta pesos vigentes."),
  A("black-litterman", "Black-Litterman", "experimental",
    "Retornos de equilibrio implícitos por optimización inversa, actualizados con views y su incertidumbre.",
    "Π = δΣw_ref; μ_BL = [(τΣ)⁻¹ + PᵀΩ⁻¹P]⁻¹[(τΣ)⁻¹Π + PᵀΩ⁻¹Q], Ω = diag(τ·PΣPᵀ)",
    "src/covariance.py black_litterman/momentum_views; δ=2.5, τ=0.05, views de momentum; apagado (IC95 incluyó 0).",
    "Π y posterior por activo en la ficha; sin views μ=Π y cov_posterior=(1+τ)Σ.",
    "Estimador alternativo; las views humanas futuras usarían este canal P/Q/Ω."),
  A("capm-mu", "CAPM para μ", "experimental",
    "μ = rf + β·prima de mercado: un solo factor para todo el retorno esperado.",
    "μ_i = rf + β_i·(prima equity 5pp), β de la ventana de estimación",
    "Solo en el PR B sin mergear; en la ficha se calcula como referencia etiquetada experimental, no adoptado (IC95 incluyó 0 en 24/24 celdas).",
    "Si difiere mucho del anchor8, la diferencia es beta, no alfa demostrado.",
    "Ninguno en producción; comparación histórica documentada."),
  A("ledoit-wolf", "Σ Ledoit-Wolf", "activo",
    "Covarianza encogida hacia una estructura simple para estabilizar la inversa con N/T no despreciable.",
    "Σ_LW = (1−δ)·Σ_muestral + δ·F, δ óptimo analítico (Ledoit & Wolf 2004)",
    "src/covariance.py covariance_matrices/estimate_cov; ventana 5 años, anualizada ×252.",
    "Número de condición ~1e3 en ventana real: usable, no inocua.",
    "Σ de perfiles, optimizadores, riesgo y contrafactual."),
  A("mp-denoising", "Marchenko-Pastur denoising", "experimental",
    "Separa eigenvalores de correlación señal de los compatibles con ruido aleatorio.",
    "λ₊ = (1+√(N/T))²; λ_i ≤ λ₊ se reemplazan por su media (traza preservada); Σ = D·C_denoised·D",
    "src/covariance.py mp_denoise_corr/mp_denoised_cov; apagado, diagnóstico en sección 02.",
    "Eigenvalores sobre λ₊ = estructura real; el resto es indistinguible de ruido.",
    "Alternativa de Σ en ablación fase 2; espectro en 02."),
  A("ewma-garch-vol", "Volatilidad EWMA / GARCH(1,1)", "diagnostico",
    "Volatilidad condicional que reacciona a shocks recientes en vez de promediar 5 años por igual.",
    "EWMA: σ²_t = λσ²_t−1 + (1−λ)r²_t−1 · GARCH: σ²_t = ω + αr²_t−1 + βσ²_t−1, pronóstico con σ²_T filtrada",
    "src/covariance.py ewma_vols (halflife 60) y src/garch.py fit_garch11 (único, Fase 0); híbridos con correlación denoised apagados.",
    "Anualizada. GARCH > histórica = estrés reciente; evaluación de pronóstico en 02 (EWMA RMSE menor que histórica).",
    "Ficha del activo, FHS de Monte Carlo, Σ híbrida experimental."),
  A("pca-factores", "Descomposición PCA de Σ", "diagnostico",
    "Cuánta varianza explican los primeros factores estadísticos y qué queda idiosincrásico.",
    "Σ ≈ B·diag(λ_top-k)·Bᵀ + D, B eigenvectores top-k",
    "src/covariance.py pca_factor_decomposition; diagnóstico en apéndice/02.",
    "PC1 grande = un solo factor de mercado domina; diversificación aparente, no real.",
    "Diagnóstico de concentración; no optimiza."),
  A("utilidad", "Perfiles por utilidad (SLSQP)", "activo",
    "Cartera que equilibra μ contra varianza según aversión λ, con topes y sin polvo.",
    "max wᵀμ − (λ/2)wᵀΣw − γ·Σw·log w, s.t. Σw=1, w≥0, topes activo/sector/clase, min 1% si se mantiene",
    "src/optimize.py utility/_solve (SLSQP, gradiente analítico, falla si no converge); λ 20/8/3 en config profiles.",
    "Peso objetivo del corte, no recomendación. Sharpe esperado in-sample ≠ OOS.",
    "Perfiles conservador/moderado/agresivo; base del contrafactual."),
  A("optimizadores", "Min-var / Max-Sharpe / Risk parity / HRP / Max-div", "activo",
    "Familia de referencia: cada uno optimiza una sola cosa y expone su costo en las demás.",
    "Min-var min wᵀΣw · Max-Sharpe max (wᵀμ−rf)/σ · RP iguala rc_i/σ²=1/N · HRP clusters por correlación · Max-div max (wᵀσ)/σ_p",
    "src/optimize.py; risk parity normalizado (corrección tarea 1), HRP exento de min_weight con topes.",
    "Comparar siempre contra 1/N OOS con IC95; in-sample max-Sharpe sobreajusta μ.",
    "Benchmarks permanentes en walk-forward y ablación."),
  A("cvxpy", "Motor cvxpy (turnover L1/L2)", "experimental",
    "Utilidad convexa que penaliza rotar: el optimizador sabe cuánto cuesta llegar a la nueva cartera.",
    "max wᵀμ − (λ/2)wᵀΣw − γ_L2‖w‖² − γ_turn‖w−w_prev‖₁, topes y min_weight en el motor",
    "src/optimize_cvxpy.py utility_cvxpy; γ_turn=0.02 candidato (rotación 4–5× menor, IC95 incluyó 0).",
    "Candidato consistente, no default: SLSQP sigue vigente.",
    "Motores experimentales en 01; ablación fase 3."),
  A("robusto-cvar-nco", "Robusto SOCP / Mean-CVaR / NCO", "experimental",
    "Tres respuestas al error de estimación: incertidumbre elipsoidal, cola y clustering.",
    "Robusto: −κ‖Σ_μ^½w‖₂ · Mean-CVaR: min CVaR₉₅ (Rockafellar–Uryasev) s.t. wᵀμ≥rf+2pp · NCO: optimizar intra/inter cluster",
    "src/optimize_cvxpy.py robust_cvxpy/mean_cvar_cvxpy/nco_cvxpy; apagados; mean-CVaR infactible degrada registrado, no aborta.",
    "NCO candidato; robusto usa Σ_μ heurística, no el posterior BL (desconectado, auditoría v3).",
    "Comparación en motores; ninguno alimenta defaults."),
  A("no-trade", "Bandas de no-operación τ=5%", "activo",
    "No rebalancear si la deriva no supera τ: la mayoría de rebalanceos mensuales son ruido caro.",
    "Operar solo si ‖w_derivado − w_objetivo‖∞ > τ; costo = Σ|Δw|×10bps cuando se opera",
    "src/backtest.py walk_forward(no_trade_tau); adoptado fase 5 con criterio predefinido en ambos universos.",
    "Turnover una vía (1/2)Σ|Δw| anualizado; τ=10% nested es candidato, no adoptado (borde de rejilla).",
    "Walk-forward y turnover publicado."),
  A("walk-forward", "Walk-forward causal", "activo",
    "Evaluación fuera de muestra honesta: cada rebalanceo usa solo pasado, con deriva y costos.",
    "En t: μ,Σ,rf(^IRX anterior) con datos ≤t; pesos derivan entre rebalanceos; costo Σ|Δw|×10bps",
    "src/backtest.py walk_forward/summarize_backtest; ventanas rolling 3a y expanding; test de truncamiento.",
    "Sharpe/CAGR/MaxDD OOS con IC95 vs 1/N; combined carga sesgo de supervivencia.",
    "Evidencia principal de adopción o rechazo de modelos."),
  A("var-cvar", "VaR / CVaR histórico y paramétrico", "activo",
    "Pérdida diaria que se supera con probabilidad 5%/1% y pérdida media más allá.",
    "VaR_q = −cuantil_{1−q}(r); CVaR_q = −E[r | r ≤ cuantil]; paramétrico normal como contraste",
    "src/risk.py var_cvar_historical/parametric; ventana de estimación 5a (portafolio y activo).",
    "Fracción diaria positiva. Histórico > paramétrico = cola pesada real.",
    "Riesgo 03 y ficha del activo; backtest Kupiec/Christoffersen."),
  A("evt", "EVT POT-GPD", "diagnostico",
    "Extrapola la cola extrema con teoría de valores extremos en vez del cuantil empírico ruidoso.",
    "Excedencias sobre u ~ GPD(ξ,β); VaR₉₉ = u + (β/ξ)[((1−p_u)/0.01)^ξ − 1]",
    "src/risk.py evt_pot_gpd; umbral percentil 95, MLE genpareto; por activo ξ inestable con pocas excedencias.",
    "ξ>0 cola paretiana; ξ≥1 CVaR no finito (se declara, no se inventa).",
    "Cola 99% en 03 y ficha; diagnóstico, no límite operativo."),
  A("kupiec-christoffersen", "Kupiec POF + Christoffersen", "diagnostico",
    "¿El VaR acierta su frecuencia y las excepciones llegan independientes o en rachas?",
    "LR_POF chi2(1) cobertura; LR_ind chi2(1) transiciones; LR_cc chi2(2)",
    "src/risk.py var_backtest causal (ventana previa 756d, shift 1) sobre retornos OOS.",
    "Pasar Kupiec y fallar Christoffersen = volatilidad agrupada (ARCH).",
    "Calibración de VaR en 03."),
  A("factores-proxy", "Atribución factorial proxy", "diagnostico",
    "Regresión sobre promedios de ETFs (mercado, duración, commodities, defensivos): descriptiva, no Fama-French.",
    "r = α + Σβ_j·f_j + ε; share_j = β_j·Cov(f_j,r)/Var(r), Σshare = R²",
    "src/risk.py factor_returns/factor_attribution (perfil) y src/asset_level.py factor_proxy_regression con SE/IC (activo). Sin datos FF formales.",
    "Shares pueden ser negativos (cobertura). Alfa proxy sin inferencia en perfil; con IC en ficha.",
    "Explicar de dónde viene la varianza; no es alfa explotable."),
  A("montecarlo", "Monte Carlo (4 motores)", "diagnostico",
    "Distribución de resultados a 1–12 meses reciclando la forma del pasado con el μ del modelo.",
    "Normal/t paramétricos; block bootstrap recentrado; FHS: z=ε/σ GARCH, bootstrap en bloques, reconstruir σ dinámica",
    "src/montecarlo.py simulate; 50.000 trayectorias, semilla fija, mismo μ y misma vol entre métodos (Fase 0), IC95 MC por fila.",
    "p5/mediana/prob. pérdida con incertidumbre de simulación; bivariado portafolio+SPY, sin rebalanceo ni drawdown de trayectoria.",
    "Escenarios 04; no es pronóstico ni garantía."),
  A("dsr", "Deflated Sharpe Ratio", "diagnostico",
    "Sharpe corregido por haber probado muchas configuraciones: el mejor de N ensayos miente.",
    "DSR = Φ((SR−SR₀)·√(T−1)/√(1−γ₃SR+((γ₄−1)/4)SR²)), SR₀ desde N y V del registro",
    "src/backtest.py dsr_table + src/registry.py; N=199 ensayos distintos (cota inferior), legacy N=35 al lado.",
    "Ningún DSR ≥0.95 con conteo honesto: evidencia insuficiente de skill de selección.",
    "Compuerta de adopción junto a PBO e IC95."),
  A("pbo-cpcv", "PBO/CSCV + purged/CPCV + nested", "diagnostico",
    "Probabilidad de que elegir la mejor estrategia in-sample la deje bajo la mediana out-of-sample.",
    "CSCV S=16 bloques, C(16,8)=12.870 combinaciones; λ=logit(rango OOS); PBO=P(λ≤0). Purged: embargo 21d. CPCV 45 splits/9 caminos. Nested: selección solo con años previos",
    "src/validation.py; diagnóstico experimental, no cambia defaults; CPCV no sustituye walk-forward causal.",
    "etf_clean PBO 0.894: selección retrospectiva no predice. combined 0.508 ≈ moneda.",
    "Validación 06 y registro 09; disciplina anti data-snooping."),
  A("hmm", "HMM de regímenes (filtrado)", "diagnostico",
    "Tres estados ocultos de mercado estimados solo con pasado: calma, transición, estrés.",
    "p_t,k = P(estado_t=k | x_1..x_t) filtrada, nunca suavizada; EM gaussiano en log-space",
    "src/timing.py GaussianHMM (piso de varianza relativo, Fase 0); features log-VIX, vol21, HYG/IEF, TNX−IRX, absorption ratio; refit trimestral.",
    "Probabilidades de mercado, no del activo; etiquetas frágiles entre refits.",
    "Contexto 07 y ficha; Σ-régimen/vol-target apagados por ablación."),
  A("ranking-ic", "Ranking + IC cross-sectional", "diagnostico",
    "Score descriptivo por activo y su validación: ¿ordena retornos futuros?",
    "IC_t = Spearman(score_t, r_t+1); ICIR = media(IC)/σ(IC) anualizado",
    "src/ranking.py rank_assets/ranking_ic causal ventana 756d.",
    "IC≈0, t no significativo: describe, no predice. Decirlo es el resultado.",
    "Diagnóstico 02/06; no alimenta pesos."),
  A("contrafactual", "Contrafactual leave-one-out", "diagnostico",
    "Qué pasa con el moderado si se retira un activo: directo renormalizado vs reoptimizado sin él.",
    "Directo: w_i=0, renormalizar. Reopt: utility λ=8 sin el activo, mismos μ/Σ/topes. Turnover cambio = (1/2)Σ|Δw|",
    "src/asset_level.py counterfactual_loo; in-sample ventana 5a, pesos fijos para CVaR/drawdown.",
    "Sharpe esperado/vol/CVaR comparables bajo mismos supuestos; no walk-forward ni recomendación de venta.",
    "Ficha 08: diversificación marginal y criterio humano informado."),
  A("registro", "Registro de experimentos", "activo",
    "Memoria append-only de todo ensayo, incluidos fallidos y descartados: sin registro, el DSR miente.",
    "Entrada = config + hiperparams + semilla + ventana + métricas + estado; dedupe por configuración distinta OOS",
    "src/registry.py + reports/experiment_registry.jsonl; backfill histórico marcado; cota inferior declarada.",
    "199 ensayos distintos; fallidos cuentan; re-evaluar baseline no duplica.",
    "N/V del DSR, sección 09 navegable, compuerta de adopción."),
  A("humano", "Criterio humano / views BL", "experimental",
    "Tesis y convicción humanas trazables, separadas del cuantitativo; views futuras como P/Q/Ω explícitos.",
    "Ω = (σ_activo/√horizonte)²·(1−c)/c con c confianza declarada: metodología documentada y calibrable, nunca equivalencia oculta",
    "frontend/components/human.tsx; localStorage + export/import JSON + commit opcional human/notes.json; pipeline nunca lo lee para pesos (test de consistencia).",
    "v1 informativo: no modifica pesos. Evaluación retrospectiva: error, hit rate, Brier, calibración, sin look-ahead.",
    "Panel 08; comparación A cuantitativo / B cuantitativo+humano / C humano solo."),
  A("futuro", "Futuro no implementado", "futuro",
    "Mu bayesiano factorial/BMA, DCC-GARCH, copulas, MC multiactivo recursivo, DRO, costos por liquidez, FF formal, point-in-time.",
    "—",
    "No existe en el repo; se nombra solo como roadmap con compuertas PBO/DSR/registro. Nunca presentado como operativo.",
    "Cualquier cifra atribuida a estos modelos hoy sería inventada: no la hay.",
    "Prioridades tras validación avanzada, según auditoría v3."),
];

const ESTADO_LABEL: Record<EstadoAlgo, string> = {
  activo: "Activo", experimental: "Experimental apagado",
  diagnostico: "Diagnóstico", futuro: "Futuro",
};
const ESTADO_CLASS: Record<EstadoAlgo, string> = {
  activo: "adopted", experimental: "candidate",
  diagnostico: "off", futuro: "off",
};

export function AlgoFichas({ ids }: { ids: string[] }) {
  const lista = ALGORITMOS.filter((a) => ids.includes(a.id));
  if (!lista.length) return null;
  return (
    <div className="algo-list">
      {lista.map((a) => (
        <Accordion key={a.id} title={`${a.nombre} · ${ESTADO_LABEL[a.estado]}`}>
          <p><span className={`tag ${ESTADO_CLASS[a.estado]}`}>
            {ESTADO_LABEL[a.estado]}</span></p>
          <h4>A · ¿Qué es?</h4><p>{a.que}</p>
          <h4>B · Fundamento matemático</h4>
          <div className="formula">{a.formula}</div>
          <h4>C · ¿Cómo está implementado?</h4><p>{a.implementacion}</p>
          <h4>D · ¿Qué refleja el resultado?</h4><p>{a.lectura}</p>
          <h4>E · ¿Cómo se utiliza en el sistema?</h4><p>{a.uso}</p>
        </Accordion>
      ))}
    </div>
  );
}

// ---- Tooltip técnico por variable (diccionario versionado) ----
export interface VarInfo {
  mide: string; formula: string; calculo: string;
  interpreta: string; limitaciones: string; implementacion: string;
}
export const VARIABLES: Record<string, VarInfo> = {
  beta: { mide: "Sensibilidad del retorno del activo ante el benchmark SPY.",
    formula: "β_i = Cov(R_i, R_m) / Var(R_m)",
    calculo: "Regresión/ covarianza en la ventana de estimación de 5 años.",
    interpreta: "β>1 amplifica al mercado; 0<β<1 defensivo; β<0 cobertura.",
    limitaciones: "Depende de la ventana; inestable; riesgo de cambio estructural.",
    implementacion: "src/asset_level.py mu_decomposition (beta_spy_ventana)." },
  mu: { mide: "Retorno esperado anual que usa el optimizador.",
    formula: "μ = 0.3·media_5a + 0.7·8% + tilt momentum, clip [−2%,16%]",
    calculo: "Ventana 5 años, shrinkage 0.7, tilt z 12-1 × 2pp acotado ±4pp.",
    interpreta: "Prior conservador, no predicción; pegado a 16% = clip.",
    limitaciones: "Media histórica ruidosa; ancla uniforme distorsiona bonos.",
    implementacion: "src/covariance.py expected_returns." },
  momentum: { mide: "Retorno acumulado k meses excluyendo el último mes.",
    formula: "Mom_k-1 = Π(1+r_t) − 1 sobre [−k·21, −21) días",
    calculo: "Precios ajustados, ventana exacta en días hábiles.",
    interpreta: "Positivo = tendencia previa; no implica continuación.",
    limitaciones: "Reversiones bruscas; solape entre ventanas k.",
    implementacion: "src/asset_level.py momentum_k_1." },
  vol: { mide: "Dispersión anualizada de retornos diarios.",
    formula: "σ_anual = std(r_diario)·√252; EWMA/GARCH condicionales",
    calculo: "Histórica 5a; EWMA halflife 60; GARCH(1,1) pronóstico σ²_T filtrada.",
    interpreta: "Mayor vol = mayor incertidumbre, no mayor retorno esperado.",
    limitaciones: "Agrupamiento ARCH: la vol de ayer no es la de mañana.",
    implementacion: "src/covariance.py ewma_vols, src/garch.py." },
  var: { mide: "Pérdida diaria superada con probabilidad 5% (VaR95) o 1% (VaR99); CVaR es la pérdida media más allá.",
    formula: "VaR_q = −cuantil_{1−q}(r); CVaR_q = −E[r|r≤cuantil]",
    calculo: "Histórico sobre la ventana de estimación del activo/portafolio.",
    interpreta: "Fracción diaria positiva; CVaR siempre ≥ VaR.",
    limitaciones: "Cuantil empírico ruidoso en 99%; población ventana ≠ OOS.",
    implementacion: "src/risk.py var_cvar_historical; ficha en asset_level." },
  evt: { mide: "Forma ξ y escala β de la cola extrema (GPD sobre excedencias).",
    formula: "P(X−u>y|X>u) ≈ (1+ξy/β)^(−1/ξ)",
    calculo: "Umbral percentil 95 de pérdidas, MLE genpareto.",
    interpreta: "ξ>0 cola paretiana pesada; ξ≥1 CVaR no finito.",
    limitaciones: "Pocas excedencias por activo: ξ inestable.",
    implementacion: "src/risk.py evt_pot_gpd." },
  contrib_riesgo: { mide: "Fracción de la volatilidad del portafolio atribuible al activo (Euler).",
    formula: "CRC_i = w_i(Σw)_i/σ_p; contribución = CRC_i/ΣCRC",
    calculo: "Σ Ledoit-Wolf y pesos del perfil en el corte.",
    interpreta: "Contribución ≫ peso = activo que manda en el riesgo.",
    limitaciones: "Depende de Σ estimada y del perfil; no es riesgo standalone.",
    implementacion: "src/risk.py risk_contributions." },
  adv: { mide: "Volumen promedio diario (acciones y USD al precio de corte): liquidez negociable.",
    formula: "ADV_k = media(volumen últimos k días); USD = ADV·precio_cierre",
    calculo: "Volumen de la caché Yahoo, k=21/63 días.",
    interpreta: "ADV bajo = impacto potencial alto; no hay modelo de impacto calibrado todavía.",
    limitaciones: "Volumen histórico, no profundidad del libro; precio de corte.",
    implementacion: "src/asset_level.py load_volume_cache." },
  sharpe: { mide: "Retorno en exceso por unidad de volatilidad.",
    formula: "Sharpe = (μ − rf)/σ; OOS sobre exceso diario con serie ^IRX",
    calculo: "In-sample con μ/Σ del modelo; OOS walk-forward causal con costos.",
    interpreta: "Comparar solo con IC95/DSR/PBO: el puntual solo miente por selección.",
    limitaciones: "No captura cola ni drawdown; sensible a la ventana.",
    implementacion: "src/optimize.py portfolio_stats; src/backtest.py." },
  pbo: { mide: "Probabilidad de que la mejor estrategia in-sample quede bajo la mediana out-of-sample.",
    formula: "PBO = P(λ≤0), λ = logit(rango relativo OOS), CSCV S=16",
    calculo: "12.870 combinaciones IS/OOS sobre series OOS causales de 9 estrategias.",
    interpreta: "0.5 ≈ moneda; 0.894 etf_clean = selección retrospectiva no predice.",
    limitaciones: "Condicional al conjunto de estrategias y a la trayectoria realizada.",
    implementacion: "src/validation.py cscv_pbo." },
  dsr: { mide: "Sharpe deflactado por número de ensayos del registro.",
    formula: "DSR = Φ((SR−SR₀)√(T−1)/√(1−γ₃SR+((γ₄−1)/4)SR²))",
    calculo: "N y V desde experiment_registry.jsonl (cota inferior).",
    interpreta: "≥0.95 sería evidencia fuerte; ninguno llega con N honesto.",
    limitaciones: "Exploración pre-registro fuera: N es cota inferior.",
    implementacion: "src/registry.py, src/backtest.py dsr_table." },
  ic: { mide: "Correlación de rangos score hoy vs retorno mañana, cross-sectional.",
    formula: "IC_t = Spearman(score_t, r_t+1); ICIR = media/σ anualizado",
    calculo: "Mensual causal, ventana score 756 días.",
    interpreta: "IC≈0 = el ranking describe, no predice.",
    limitaciones: "Solape temporal; una sola trayectoria de meses.",
    implementacion: "src/ranking.py ranking_ic." },
};

export function VarTip({ id, children }: { id: string; children: ReactNode }) {
  const [open, setOpen] = useState(false);
  const v = VARIABLES[id];
  if (!v) return <>{children}</>;
  return (
    <span className="vartip-wrap">
      <button type="button" className="vartip-btn" aria-expanded={open}
        aria-label={`Qué es ${id}`} onClick={() => setOpen(!open)}>
        {children}<span aria-hidden="true"> ⓘ</span>
      </button>
      {open && (
        <span className="vartip" role="note">
          <strong>{id.toUpperCase()}</strong>
          <span><b>¿Qué mide?</b> {v.mide}</span>
          <span className="mono">{v.formula}</span>
          <span><b>¿Cómo se calcula?</b> {v.calculo}</span>
          <span><b>Interpretación.</b> {v.interpreta}</span>
          <span><b>Limitaciones.</b> {v.limitaciones}</span>
          <span><b>Implementación.</b> {v.implementacion}</span>
        </span>
      )}
    </span>
  );
}
