# Arquitectura dashboard v3 — Fases A (auditoría) y B (catálogos)

Base: main `db8f05a` (Fase V validación; frontend editorial D3; corte 2026-12-31;
PBO etf_clean 0.894, combined 0.508; DSR N=199, ninguno ≥0.95).
**Sin implementación**: este documento es para revisión de Fernando antes de las
fases C–G. Nada pusheado, ningún modelo tocado.

Leyenda de disponibilidad: ✅ existe en `latest.json`/reports · ➕ exportador
aditivo desde artefactos existentes (transformación, sin modelo nuevo) ·
🔧 cálculo nuevo en `src/` (datos ya disponibles) · ❌ no disponible con la
fuente actual (Yahoo adjclose, sin segunda fuente).

---

## 1. Auditoría del dashboard actual

### 1.1 Estado y mapeo a la arquitectura 00–10 propuesta

Frontend: Next.js export estático, `frontend/app/page.tsx` (782 líneas),
`components/charts/{infra,ablation,risk,series}.tsx` (D3 matemática + React SVG),
`components/ui.tsx` (Segmented, Accordion, Copy/Anchor), `lib/{data,format}.ts`.
`latest.json` 944 KB: claves v1 + `v2` (universos combined/etf_clean, ablación
153 filas, registro resumen, topes, mapas sector/clase).

| Actual | Contenido | → Propuesta |
|---|---|---|
| Hero + Veredicto v2 + 5 KPI | veredicto honesto, corte, τ, DSR N | **00 Executive Summary** (ampliar: PBO, DSR honesto, defaults activos vs experimentales) |
| 01 Veredicto v2 y ablación | forest plot ΔSharpe IC95, scatter turnover | 00 (resumen) + **06 Validation** (detalle) |
| 02 Perfiles por utilidad | dumbbell peso/riesgo (solo moderado completo), exposición sector/clase, tabla posiciones | **01 Portfolio Construction** |
| 03 Optimizadores y motores | frontera in-sample vs OOS iso-Sharpe | 01 + **02 Statistical Estimation** (mu/Sigma hoy sin sección propia: viven en metodología/apéndice) |
| 04 Riesgo, colas y factores | histograma OOS+VaR/EVT, factores proxy, backtest VaR | **03 Risk Intelligence** |
| 05 Monte Carlo | fan 4 métodos nodos reales, tira terminal | **04 Monte Carlo & Scenarios** |
| 06 Walk-forward | riqueza+drawdown sincronizados, pesos OOS apilados, turnover/DSR/breakeven | **05 OOS Performance** (+ estabilidad → 06) |
| 07 Ranking | IC mensual, t/ICIR | 02/06 (diagnóstico, no señal) |
| 08 Regímenes | probs filtradas HMM + SPY + subseñales score, score legado separado | **07 Market Regimes** |
| 09 Metodología y defaults | defaults, definiciones | repartir: explicabilidad por sección + **10 Appendix** |
| 10 Apéndice EDA y covarianza | EDA por activo (tabla), diagnósticos covarianza | **10 Appendix**; EDA por activo alimenta **08 Asset-Level** |
| — ausente — | ficha por activo, notas humanas, views | **08 Asset-Level Research (nuevo, obligatorio)** |
| — parcial — | registro solo como resumen (n_entradas/n_ensayos) en validación | **09 Experiment Registry (nuevo: tabla navegable)** |

### 1.2 Fortalezas a conservar
Identidad editorial clara ya implementada (tokens §1.4); veredicto honesto arriba;
degradaciones rotuladas (contrib. riesgo solo moderado, SPY mensual, subseñales
score, breakeven nulos anotados); selector global de universo; acordeones
«∑ Matemáticas, código y limitantes» por sección; tabular-nums; reduced-motion;
focus-visible; sin NaN en prerender; claves v1 preservadas por el exportador.

### 1.3 Brechas y redundancias
- **Sin nivel activo**: el EDA/ranking/asignación por ticker existen como tablas
  planas (46 filas) sin selección ni ficha; no hay descomposición de mu, riesgo
  individual, rolling, correlaciones por activo ni contrafactual.
- **Explicabilidad desigual**: acordeones por sección con fórmulas reales, pero
  no los 5 bloques por algoritmo (qué/fundamento/implementación/lectura/uso)
  ni tooltip técnico por variable; varios estimadores experimentales (BL, MP,
  cvxpy, robusto, CVaR, NCO, régimen) se nombran sin ficha completa.
- **Registro invisible**: 315 entradas/199 ensayos solo como conteo; no se puede
  inspeccionar qué se probó, qué falló ni qué se descartó.
- **Validación avanzada enterrada**: PBO/CPCV/purged/nested (Fase V) sin
  visualización dedicada de sesgo de selección; DSR en barras sin contexto N/V.
- **Redundancia**: forest plot + scatter turnover + tabla ablación repiten
  ΔSharpe/turnover (conservar forest en 00/06, scatter a 06, tabla a apéndice);
  frontera in/OOS y dumbbell se solapan con tablas de perfiles (mantener gráfica,
  tabla compacta); score legado 0–100 ya separado: candidato a apéndice si 07
  crece. EDA completo (23 columnas × 46) → apéndice + ficha activo.
- **QA visual directo pendiente** desde el rediseño (sin navegador headless en
  el entorno): overflow/ejes/tooltips a 1440×900 y 390×844 sin verificar en
  navegador real. Debe cerrarse en Fase F, no heredarse.

### 1.4 Tokens visuales a conservar (no rediseñar)
Papel `#FAF9F6`, superficie `#FFFFFF`, sutil `#F3F2EE`, hairline
`rgba(15,23,42,0.08)`, grid `rgba(15,23,42,0.06)`, tinta `#111315`,
secundario `#525866`, metadatos `#767D8A`; datos: Moderado `#1D4ED8`,
1/N `#18181B`, SPY `#64748B` discontinuo, positivo `#15803D`, alerta `#B45309`,
riesgo `#B91C1C`, secundarias teal/índigo/ciruela/bronce. Newsreader +
Inter + IBM Plex Mono auto-hospedadas; tabular-nums lining-nums; movimiento
`cubic-bezier(0.23,1,0.32,1)` 150–240 ms; segmented con indicador deslizante;
acordeones grid 0fr→1fr. Color solo con significado estadístico (verde
favorable / rojo riesgo / azul estimación-modelo / gris benchmark), conforme a
la spec: la paleta actual ya cumple; solo auditar usos decorativos al migrar.

---

## 2. Inventario de variables por activo (spec 3.2–3.7)

Universos: combined 46 (18 ETF + 28 acciones), etf_clean 18 ETF; solape 13 ETF.
Ventana estimación actual: 5 años (`estimation_years`), EDA histórico completo
desde 2010 (inicio común 2013-01-02 por ABBV; obs por activo en `eda.obs`).

### 3.2 Identificación y contexto
| Variable | Estado | Fuente exacta / nota |
|---|---|---|
| Ticker, tipo ETF/acción | ✅ | `asignacion_moderado[].ticker/tipo`, `meta.etfs/stocks` |
| Nombre del activo | ❌→🔧 | No existe en pipeline; requiere tabla estática curada en config (46+18 nombres, verificables) o fuente externa. No inventar: tabla manual revisada por Fernando |
| Sector / clase | ✅ | `v2.mapa_sectores` (34), `v2.mapa_clases` (49); ETF amplios sin sector (correcto) |
| Industria | ❌ | Yahoo adjclose no la trae; sin segunda fuente |
| Precio actual + fecha | ✅ | `asignacion_moderado[].precio`, `meta.as_of` (corte, no tiempo real: rotular) |
| Market cap | ❌ | No descargado; chart API no lo da fiable histórico. No inventar |
| Volumen / ADV | 🔧 | `src/data.py` ya descarga `volume` en caché cruda pero `load_universe` solo expone adjclose/close; exponer volumen = cambio en data.py + ADV 21/63d. Datos existen |
| Volatilidad, beta, corr. benchmark | ✅ | `eda.vol_anual/beta_spy`, `ranking.beta_spy/corr_portafolio` (corr. con SPY: 🔧 desde retornos) |
| Peso actual/objetivo/máximo | ✅/➕ | objetivo moderado ✅; pesos por perfil/optimizador en `perfiles/optimizadores[].pesos` y `weights.csv` (16 estrategias); «actual» = objetivo del corte (no hay cartera real: rotular); máximo = tope config (20% acción/35% ETF) ➕ |
| Disponibilidad/última actualización | ✅ | `meta.data_sources`, `cache_fallback_tickers`, `fetched_at_utc` por universo |

### 3.3 Retorno esperado
| Variable | Estado | Fuente |
|---|---|---|
| Media histórica, geométrica, aritmética | ✅/🔧 | `eda.ret_anual/media_diaria`; geométrica 🔧 desde precios (distinguir) |
| Momentum 12-1 | ✅ | `ranking.momentum_12_1`, `timing.scores_activos.mom_12_1` |
| Momentum 6-1, 3-1 | 🔧 | Misma función generalizada sobre retornos existentes |
| Vol histórica | ✅ | `eda.vol_anual`, `ranking.vol`, `asignacion.vol` |
| Expected return (activo, anchor8) | ✅ | `expected_returns.csv`, `ranking.ret_esperado` |
| Shrinkage target/coef. | ✅ config | ancla 8%, `anchor_shrink=0.7`, `momentum_weight=0.02`, compresión tanh escala 0.08; descomposición aditiva por activo (media encogida + tilt) 🔧 exportar componentes — ojo: tanh final NO es aditiva, mostrar pre/post compresión |
| Priors por clase (rf+prima) | 🔧/➕ | `covariance.class_priors` existe (experimental apagado); exportar como estimador alternativo |
| CAPM expected return | ⚠️ | Solo en PR B sin mergear (opción apagada, no merge recomendada); beta ✅ pero mu CAPM no operativo: mostrar como experimental/no adoptado o omitir hasta decisión |
| BL implied Π / posterior | 🔧 | `covariance.black_litterman` existe (apagado); Π y posterior por activo exportables como estimadores alternativos, no aditivos |
| Alpha estimado | ✅ parcial | `eda.alpha_anual` (vs SPY, histórico completo, sin SE/IC: rotular) |
| Posterior bayesiano, intervalos creíbles, incertidumbre mu | ❌ | No implementado (Fase mu bayesiano pendiente); `cov_posterior` BL existe internamente pero nadie lo consume ni se exporta por activo. No presentar como operativo |
| Factor exposures (mu) | ❌ | Sin modelos factoriales de retorno (ver 3.5) |

Visualización: estimadores como puntos independientes con banda cuando exista
incertidumbre; descomposición solo de la cadena anchor8 (media→shrinkage→tilt→
tanh) marcando el paso no lineal.

### 3.4 Riesgo individual
| Variable | Estado | Fuente |
|---|---|---|
| Vol histórica / EWMA / GARCH | ✅/🔧 | histórica ✅; EWMA `covariance.ewma_vols` y GARCH `src/garch.py` existen para covarianza híbrida, no exportados por activo 🔧 |
| Beta, downside deviation | ✅/🔧 | beta ✅; downside por activo 🔧 (portafolio ✅ `riesgo.downside_dev_anual`) |
| VaR/CVaR por activo | 🔧 | Histórico sobre retornos del activo, ventana 5a; hoy solo portafolio |
| Max drawdown, skew, kurtosis | ✅ | `eda.max_drawdown/skew/kurtosis_exceso` (+ p5/p95, JB/ADF/KPSS/Ljung-Box/ARCH-LM) |
| EVT por activo (ξ, β) | 🔧 | `risk.py` POT-GPD existe para portafolio moderado; por activo = 46 ajustes, barato; n excedencias pequeño en activos defensivos: rotular inestabilidad |
| Corr. con portafolio | ✅ | `ranking.corr_portafolio` (moderado) |
| Contribución marginal/componente al riesgo | ✅ parcial | `asignacion_moderado.contrib_riesgo` solo moderado; conservador/agresivo 🔧 con Σ LW (cálculo estándar, no modelo nuevo) |
| Contribución a CVaR | 🔧 | Euler sobre escenarios históricos de la ventana; no existe hoy |

### 3.5 Factoriales
Formal FF3/FF5/Carhart: ❌ no implementado, sin datos de factores (Ken French
sería fuente externa nueva: decisión). Hoy: atribución **proxy** por perfil
(`factor_attribution.csv`: mercado SPY, duración IEF/TLT, commodities DBC/XLE,
defensivos XLP/XLU; beta, share varianza, R², alfa) — descriptiva, sin SE/IC.
Por activo: regresión proxy 🔧 (mismos proxies, con SE/IC/significancia/ventana
y estabilidad rolling: todo calculable). Value/size/profitability/investment/
quality/low-vol/carry/macro: ❌ sin proxies honestos en el universo actual
(low-vol y momentum sí como características 🔧, no factores). Etiquetar
«proxy» en UI siempre; nunca «Fama-French».

### 3.6 Temporal / rolling
Retornos, vol, momentum, drawdown, beta, correlación, autocorrelación, skew/
kurtosis rolling, volumen/liquidez: 🔧 todo desde series en caché (precios +
volumen si se expone). No existe ninguna serie rolling por activo exportada hoy
(solo `weights_oos`, equity OOS, IC, HMM mensual). Costo de tamaño: ver §7.
Régimen: probs filtradas HMM ✅ mensuales de mercado (`timing.historia` 138
meses), no por activo: en la ficha = contexto de mercado sombreado, no
«régimen del activo». Cambios de régimen por activo ❌.

### 3.7 Posición y contrafactual
Peso óptimo por estrategia ✅ (`weights.csv` 16 columnas), mínimo 0 / min_weight
1% si se mantiene, máximo tope ✅ config; contribución a retorno esperado 🔧
(w·mu), a varianza ✅ moderado / 🔧 otros perfiles, a CVaR 🔧; correlación con
demás activos 🔧 (matriz Σ LW ya calculada, no exportada: 46×46); diversificación
marginal 🔧 (Δvol al añadir ε). **Contrafactual leave-one-out**: no existe.
Dos variantes a distinguir: (a) eliminación directa renormalizando, (b)
reoptimización sin el activo. Costo: ver §7. Métricas comparables in-sample
(Sharpe esperado, vol, CVaR histórico ventana) 🔧; MaxDD/turnover contrafactual
exigen walk-forward sin activo = caro y con sesgo de selección: proponer fuera
de alcance v1 de la ficha o solo para top posiciones (decisión Fernando).

---

## 3. Catálogo de algoritmos (inventario para fichas de 5 bloques)

Estado: **A** activo default · **E** experimental apagado · **D** diagnóstico ·
**F** futuro no implementado (nunca presentar como operativo).
Cada ficha Fase B/C: A qué es · B matemática (fórmula/variables/supuestos/
validez) · C implementación real (archivo/función/params/ventana) · D lectura
(unidad/rango/señales/incertidumbre/límites) · E uso en el sistema/dependencias.

**Datos/estimación:** Yahoo adjclose+causalidad rf serie (A, `data.py`,
`backtest._rf_at`); mu anchor8 shrinkage+momentum+tanh (A, `covariance.
expected_returns/estimate_mu`); priors por clase (E); Black-Litterman Π/vistas
momentum/Ω/posterior (E, `black_litterman/momentum_views`); CAPM mu (E, PR B
sin mergear, no recomendado); Sigma Ledoit-Wolf (A); muestral/EWMA diagnóstico
(D); Marchenko-Pastur denoising (E); EWMA/GARCH-diag + corr denoised híbrida
(E, `garch.py` unificado Fase 0); PCA factor decomposition (D,
`pca_factor_decomposition`); EDA tests JB/ADF/KPSS/Ljung-Box/ARCH-LM (D,
`stats_eda.py`); ranking score + IC Spearman/ICIR (D, `ranking.py`).
**Optimización:** equal weight 1/N (A benchmark); min-varianza, max-Sharpe,
risk parity normalizado, HRP topes, max-diversificación, perfiles utilidad+
entropía SLSQP (A, `optimize.py`); cvxpy utilidad turnover L1/L2 (E), robusto
SOCP κ (E), mean-CVaR Rockafellar-Uryasev (E), NCO (E candidato); topes
consolidados sector/clase + min_weight (A); no-trade τ=5% (A adoptado con
evidencia); Sigma-régimen y vol-targeting (E, `regime.py`).
**Riesgo:** VaR/CVaR histórico y paramétrico normal (A/D, `risk.py`); EVT
POT-GPD (D); Kupiec POF + Christoffersen (D); atribución factorial proxy (D);
estrés histórico COVID/2022/2018Q4 (D); ulcer/downside/tracking/beta (D).
**Monte Carlo:** normal, t-Student (df estimado), block bootstrap recentrado,
FHS GARCH/EWMA (D comparativos, vol alineada Fase 0, IC95 MC; bivariado
portafolio+SPY, sin rebalanceo/costos/drawdown trayectoria: límite declarado).
**Validación:** walk-forward rolling/expanding causal con deriva y costos
Σ|Δw|×10bps (A, `backtest.py`); IC95 block bootstrap pareado y stationary
Politis-Romano (D); DSR con N/V del registro (D, `registry.py`); breakeven bps
(D, mayormente sin raíz); PBO/CSCV S=16, purged CV embargo 21d, CPCV 45/9,
nested τ (D experimental, `validation.py`, no cambian defaults); registro de
experimentos append-only (A infraestructura).
**Regímenes/timing:** HMM gaussiano 3 estados log-space probs filtradas,
features log-VIX/vol21/HYG-IEF/pendiente/absorption ratio (D/E, `timing.py`,
`regime.py`); score 0–100 legado tendencia/contrarian/régimen/estrés/
estacionalidad (D contexto histórico, sin alfa OOS demostrado); estacionalidad
encogida (D).
**Futuro F (no operativo):** mu bayesiano factorial FF/Carhart/BMA/BL
jerárquico con posterior consumible; DCC/GO-GARCH; copulas; MC multiactivo
recursivo; DRO/optimización bayesiana; costos por liquidez ADV/impacto;
alfa factorial con inferencia; point-in-time/survivorship corregido.
Completitud: inventario cruzado contra `src/*.py` (15 módulos) y config;
sin funciones huérfanas relevantes fuera de utilidades internas.

---

## 4. Matriz de gráficas: existentes, nuevas, apéndice

| Gráfica | Pregunta | Datos | Destino |
|---|---|---|---|
| Forest ΔSharpe IC95 ablación | ¿algo supera a 1/N? | ✅ 153 filas | 00 resumen + 06 detalle |
| Scatter turnover vs Sharpe | costo operativo de cada etapa | ✅ | 06 |
| Dumbbell peso vs riesgo | asimetría capital/riesgo | ✅ moderado, 🔧 otros perfiles | 01 y 08 (activo resaltado) |
| Exposición sector/clase vs topes | concentración | ✅ | 01 |
| Frontera in-sample vs OOS iso-Sharpe | sobreajuste max-Sharpe | ✅ | 01/02 |
| Histograma OOS + VaR/EVT | cola real vs normal | ✅ | 03 |
| Factor bars proxy | de dónde viene la varianza | ✅ perfil, 🔧 activo | 03 y 08 |
| Backtest VaR obs vs esp | calibración VaR | ✅ agregados | 03 |
| Fan MC + tira terminal | distribución 12m por método | ✅ | 04 |
| Riqueza + drawdown sincronizados | trayectoria OOS y costo en CAGR | ✅ | 05 |
| Pesos OOS apilados | churn vs estabilidad | ✅ top-12+Otros | 05/06 |
| Turnover/DSR/breakeven barras | eficiencia y selección | ✅ | 06 (DSR con N/V contexto) |
| IC ranking mensual | ¿el score predice? No | ✅ | 06 o apéndice |
| HMM probs + SPY + subseñales | régimen y estrés | ✅ score subseñales | 07 |
| **Correlation matrix + espectro** | estructura dependencia, eigen | 🔧 Σ/corr LW + PCA ya calculado | **02 nueva** (heatmap 46 ordenado por cluster; espectro vs MP λ+) |
| **Vol forecast evaluation** | ¿EWMA/GARCH predicen vol? | 🔧 backtest causal vol realizada vs pronóstico | **02/03 nueva** (no existe evaluación hoy) |
| **Risk contribution dynamics** | cómo migra el riesgo OOS | 🔧 weights_oos × Σ rodante: caro, mensual top estrategias | 03 nueva degradada (moderado+1/N) |
| **Tail & drawdown** | episodios extremos | ✅ equity/drawdown + estrés | 03 (fusionar, no duplicar) |
| **PBO/selection bias** | degradación IS→OOS, λ CSCV | ✅ validation_avanzada (distribución λ a exportar ➕) | **06 nueva** |
| **Factor/alpha attribution** | alfa tras proxies | ✅ perfil sin inferencia; 🔧 con SE | 03, rotular proxy |
| **Allocation stability** | dispersión pesos entre folds | ✅ estabilidad_pesos + pesos_oos | 06 |
| **HMM diagnostics** | persistencia, ocupación, features | 🔧 matriz transición/ocupación no exportadas | 07 nueva |
| Asset: descomposición mu | qué compone la estimación | 🔧 componentes anchor8 + alternativos | 08 nueva |
| Asset: risk profile | riesgo vs portafolio | ✅/🔧 §3.4 | 08 nueva |
| Asset: rolling characteristics | estabilidad temporal | 🔧 series §7 | 08 nueva |
| Asset: factor forest proxy | exposiciones con IC | 🔧 regresión proxy | 08 nueva |
| Asset: vs portfolio | beta/corr/contribuciones | ✅/🔧 | 08 nueva |
| Asset: correlation network | vecindario de correlación | 🔧 top-k correlaciones (no grafo completo 46) | 08 nueva degradada a barras top-k + mini-red |
| Asset: regime exposure | retorno activo por régimen | 🔧 retornos activo × probs filtradas mensuales | 08 nueva (descriptiva) |
| Asset: counterfactual | efecto retirar activo | 🔧 §7 | 08 nueva |
| Human notes / quant vs human | criterio trazable | diseño §6 | 08 nueva |
| EDA tabla completa, estacionalidad, score legado detalle | referencia | ✅ | **10 apéndice** |

---

## 5. Arquitectura de navegación 00–10

Nav lateral 220px scroll-spy (conservar) con numeración 00–10 y drawer móvil;
header: corte, ^IRX, τ, DSR N, PBO, selector global universo (afecta 00–08;
09 registro global; 10 mixto). Estado activo (ticker) en URL hash
(`#activo/KO`) para enlace directo y persistencia al cambiar universo si el
ticker existe en ambos (13 ETF solapados; si no, aviso y fallback a mayor peso).
Patrón por sección: título + veredicto honesto → gráfica → tabla → acordeón
5 bloques por algoritmo → tooltips por variable (componente único con
diccionario de variables versionado junto al catálogo §3). 08 con pestañas
internas (Resumen / Retorno / Riesgo / Factores / Temporal / Posición y
contrafactual / Notas humanas) para no alargar la página; buscador ticker con
filtro sector/clase/universo/disponibilidad. Móvil 390px: selector activo
sticky dentro de 08, tablas scroll-x primera columna sticky, gráficas altura
reservada sin CLS. Degradación: sin bloque asset/human, secciones se omiten
sin romper v1/v2 (tipos opcionales, patrón ya usado).

Contenido: 00 veredicto+KPI+PBO/DSR+defaults; 01 perfiles/optimizadores/
topes/frontera; 02 mu/Sigma estimadores, correlación/espectro, vol forecast,
ranking-IC; 03 VaR/EVT/factores/estrés/contribuciones; 04 MC métodos+IC+
límites; 05 walk-forward riqueza/drawdown/tablas; 06 ablación/PBO/CPCV/
purged/nested/DSR/estabilidad; 07 HMM/régimen/score legado; 08 ficha activo;
09 registro navegable (filtros origen/estado/universo, fallidos visibles);
10 EDA, definiciones, auditoría, limitaciones, reproducibilidad.

---

## 6. Human-in-the-loop en GitHub Pages (diseño, decisión pendiente)

Restricción dura: sitio estático público, sin backend, sin credenciales en
frontend. Opciones:
- **A. localStorage**: notas/views solo en el navegador de Fernando; cero
  exposición, cero fricción; se pierde al cambiar dispositivo/borrar caché;
  no auditable en repo; export/import JSON manual como respaldo.
- **B. JSON en repo vía commit manual**: `human/notes.json` versionado,
  historial git real, pipeline lo lee solo para evaluación retrospectiva
  (nunca para pesos); fricción: editar/commitear a mano o pegar export de A.
- **C. GitHub Issues/PR como formulario**: trazable pero público, fricción
  alta, parseo frágil. No recomendada.
**Recomendación: A + export/import + B opcional** — captura en localStorage,
botón exportar JSON; si Fernando quiere historial auditable, commitea el
archivo (él o Muse con su aprobación) y la corrida semanal lo incorpora
solo a la evaluación retrospectiva. Nada humano entra al optimizador en v1.

Esquema nota: `{id, ticker, created_at, updated_at, thesis, catalysts[],
risks[], regulatory, fundamental_outlook, business_quality, moat, events[],
unmodeled_risks, conviction 1-5, horizon_months, review_date,
qualitative{fundamental,competitive,management,valuation,macro,event_risk,
liquidity} 1-5|null, history[{ts, field, old, new}]}`. Separación garantizada:
namespace `human.*` fuera de `latest.json` cuantitativo; pipeline semanal no
lee notas para calcular pesos (test de consistencia que lo verifique).

Views BL futuras (diseño, no v1): `{id, assets[], direction, magnitude_annual,
horizon, confidence, rationale, created_at, expires_at}` → P fila, Q magnitud;
Ω desde confianza con metodología documentada y calibrable: p. ej.
Ω = (σ_activo/√horizonte_años)² · (1-c)/c con c∈(0,1) confianza declarada,
sensibilidad mostrada antes de aplicar; nunca equivalencia arbitraria oculta.
Comparación A cuantitativo / B cuantitativo+humano / C humano solo: solo
simulación etiquetada hasta que la evaluación retrospectiva acumule evidencia.
Evaluación: al expirar view, retorno realizado vs Q (error), hit rate direccional,
Brier si probabilidad declarada, calibración por bucket de confianza, Δ vs
baseline cuantitativo en la misma ventana, efecto portafolio solo si se aplicó
en simulación registrada. Timestamp inmutable: prohibido editar Q tras crear
(solo nueva versión enlazada).

**Decisión Fernando:** ¿A sola, A+B, o B como fuente única?

---

## 7. Contratos de datos y costo

Contrato por variable: `{ticker, fecha, universo, ventana, modelo, valor,
unidad, disponibilidad: ok|no_disponible|proxy|experimental, fuente, params}`.
En JSON, estructura columnar por activo para tamaño:
`asset_level: {meta{...}, activos: {KO: {identidad, retorno{...}, riesgo{...},
factores[], posicion{...}, contrafactual{...}}}, rolling: {...}}` con
diccionario de unidades/ventanas en meta, no repetido por valor.

Tamaño: escalares por activo ~120 valores × 64 fichas (46+18, solape duplicado
por universo porque mu/Σ difieren) ≈ 60–90 KB. Rolling mensual 10 años
(120 puntos) × 6 series (retorno 12m, vol, beta, corr, drawdown, momentum)
× 64 ≈ 460k números ≈ 2.5–3.5 MB sin comprimir: demasiado junto a 944 KB
actuales. Mitigación: rolling semanal→mensual ya aplicado, 3 series core
(vol, beta, drawdown) + resto bajo demanda imposible en estático; o archivo
separado `frontend/data/assets.json` cargado solo al abrir 08 (static export
lo permite, mismo origen, sin API): recomendado, latest.json queda <1.2 MB y
assets.json ~1–1.5 MB con redondeo 4 decimales. Correlaciones top-10 por
activo en vez de matriz completa en ficha (matriz 46×46 solo combined en 02,
~2k números, trivial).
Contrafactual: reoptimizar moderado sin cada activo = 46+18 optimizaciones
SLSQP sobre Σ 5a: segundos en total (cada solve <0.5 s medido en pipeline),
viable semanal; eliminación directa trivial. Walk-forward contrafactual
46×132 rebalanceos: no viable semanal ni estadísticamente limpio (selección);
fuera de v1. Registrar contrafactuales en registry como diagnóstico, no como
ensayos de selección (no inflar N del DSR: no se elige estrategia con ellos;
documentar regla).

---

## 8. Plan fases C–G, tests, riesgos, decisiones

- **C Asset-Level**: exportador aditivo `assets.json` + cálculos 🔧 acotados
  (momentum 6-1/3-1, EWMA/GARCH vol, VaR/CVaR/EVT activo, contribuciones
  perfiles, correlaciones top-k, rolling mensual, contrafactual in-sample
  directo+reoptimizado, regresión factorial proxy con SE). Frontend ficha con
  pestañas. Sin tocar defaults ni pesos.
- **D Human-in-the-loop**: notas localStorage + export/import (+B si aprueba),
  evaluación retrospectiva vacía hasta acumular views; views BL solo diseño/
  simulación etiquetada.
- **E Visualizaciones**: reorganización 00–10, gráficas nuevas §4, tooltips y
  fichas 5 bloques desde catálogo §3, registro navegable 09.
- **F Integración/validación**: tests consistencia dashboard=Python (muestreo
  de valores JSON vs CSV/reports), degradación sin bloques nuevos, build,
  smoke, QA visual real 1440×900/390×844 (cerrar deuda), accesibilidad.
- **G Publicación**: branch, PR con antes/después, CI verde, merge+deploy solo
  con aprobación, limitaciones documentadas.

Riesgos: tamaño JSON/bundle (ya 426 kB First Load), page.tsx monolito al
crecer (partir por secciones), fricción notas humanas, tentación de presentar
proxies como factores formales, contrafactual malinterpretado como recomendación.
Decisiones/defaults propuestos: almacenamiento humano A+B opcional;
contrafactual solo in-sample moderado (directo+reoptimizado); rolling mensual
10a 6 series en assets.json separado; nombres de activos tabla curada en
config para su revisión; sin FF formal hasta decidir fuente externa.
