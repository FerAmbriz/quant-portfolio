# Auditoría v3 — diagnóstico matemático y estadístico (sin implementación)

Fecha: 2026-12-31. Base auditada: `~/workspace/quant-v2-prep`, contenido mergeado a
main hasta el rediseño frontend (dfd89f6; modelos v2 en a64472d), corte de datos
2026-12-31. No se modificó código. Tests ejecutados hoy con el venv del proyecto:
`tests/smoke.py` OK, `tests/smoke_timing.py` OK, `tests/unit_correcciones.py` OK,
`tests/unit_v2.py` OK. Principio: complejidad no es calidad; lo que sigue distingue
**verificado** (código leído, test o sonda numérica ejecutada) de **sospechado**.

No existen `src/factors.py` ni `src/models.py`: la atribución factorial vive en
`src/risk.py` (`factor_returns`, `factor_attribution`) y no hay módulo de modelos
factoriales de retornos. Esa ausencia es en sí un hallazgo para la Fase II/IX.

## 1. Mapa de arquitectura

```
Yahoo chart API (adjclose, sin clave)
  └─ src/data.py        fetch_ticker (caché JSON 20h, fallback a caché viejo
                        etiquetado), load_universe, alignment_summary,
                        trim_incomplete_tail, daily_returns (pct_change)
  └─ run_weekly.py      orquesta por universo (combined + etf_clean):
       ├─ src/stats_eda.py    asset_stats (EDA por activo), perf_metrics,
       │                      _excess_returns (rf serie, ffill)
       ├─ src/covariance.py   mu (anchor8/clase/BL) y Sigma (LW/MP/EWMA/GARCH/PCA)
       ├─ src/optimize.py     SLSQP: min-var, max-Sharpe, risk parity, HRP,
       │                      max-diversificación, 1/N, perfiles utility+entropía;
       │                      topes consolidados sector/clase, min_weight post-proceso
       ├─ src/optimize_cvxpy.py  utilidad L1/L2, robusto SOCP, mean-CVaR, NCO
       ├─ src/regime.py       features HMM multivariadas, probs filtradas,
       │                      Sigma por régimen, vol targeting
       ├─ src/timing.py       GaussianHMM (EM propio, diagonal), score legado 0-100
       ├─ src/backtest.py     walk-forward mensual con deriva y costos, no-trade,
       │                      IC bootstrap pareado/estacionario, DSR, breakeven
       ├─ src/risk.py         VaR/CVaR, contribuciones, estrés, Kupiec/
       │                      Christoffersen, EVT POT-GPD, atribución factorial proxy
       ├─ src/montecarlo.py   MC bivariado portafolio/SPY: normal, t, block
       │                      bootstrap, FHS GARCH/EWMA (50k trayectorias)
       ├─ src/ranking.py      score cross-sectional + IC Spearman causal OOS
       └─ src/report.py       report.md por corte
  └─ run_timing.py      score/historia HMM, validación de reglas, quintiles
  └─ reports/<corte>/   CSV/JSON/MD por universo (etf_clean/ anidado),
                        weights_oos/, validation.json, run_meta.json
  └─ scripts/export_frontend_data.py  -> frontend/data/latest.json (898 KB)
  └─ frontend/          Next.js 15 static export, basePath /quant-portfolio,
                        suite D3 (React renderiza SVG, D3 matemática)
  └─ .github/workflows  ci.yml (smoke+frontend), deploy.yml (Pages),
                        weekly.yml (viernes 22:30 UTC, timeout 60 min,
                        pipeline+timing+smoke+export+commit+deploy)
```

Contrato frontend: `latest.json` con claves v1 + bloque `v2` (universos, ablación
153 filas, validación). Esquema aditivo retrocompatible; degradación sin bloque v2
verificada en el rediseño. Todo parámetro vive en `config.yaml` (semilla 20261229);
`run_meta.json` registra corte, hash de config y origen de datos por serie.

Baseline reproducible verificado en `reports/ablation_v2.md`: v1_baseline corte
2026-12-30 (1/N Sharpe 0.960, moderado 0.777) y cierre v2 corte 2026-12-31
(combined 1/N 0.978 / moderado 0.753; etf_clean 1/N 0.595 / moderado 0.557),
reproducidos en los CSV de `reports/2026-12-31/`.

## 2. Inventario de modelos y estado

| Componente | Estado | Evidencia |
|---|---|---|
| mu anchor8 (media 5a encogida 70% a 8% + momentum 12-1, clip [-2,16]%) | **Activo (default)** | config estimation.mu_method |
| mu priors por clase (rf+5/1/1.5/0.5pp) + tanh | Experimental, apagado | ablación fase 2, IC incluye 0 |
| mu Black-Litterman (Pi=delta Sigma w_ref, views momentum, Omega diag) | Experimental, apagado | mejora puntual, IC incluye 0, MaxDD peor |
| mu CAPM rf+beta·prima (PR B) | **No mergeado**, opción off en branch | IC incluye 0 en 24/24 celdas |
| Sigma Ledoit-Wolf | **Activo (default)** | config estimation.cov_method |
| Sigma MP denoised / EWMA-denoised / GARCH-denoised | Experimental, apagado | ablación fase 2 |
| PCA factorial Sigma=B Sigma_f B'+D | Diagnóstico | pca_diagnostic.csv |
| Optimizadores SLSQP (min-var, max-Sharpe, RP, HRP, max-div, 1/N) | **Activos** | OPTIMIZERS |
| Perfiles utility+entropía SLSQP | **Activos (default)** | engine: slsqp |
| Motor cvxpy utilidad L1/L2 | Candidato, apagado | turnover /4-5 sin perder Sharpe, IC incluye 0 |
| Robusto SOCP (Sigma_mu heurística) | Experimental | fase 3 |
| Mean-CVaR Rockafellar-Uryasev | Experimental | fase 3 |
| NCO | Candidato consistente | fase 3 |
| HMM 3 estados multivariado, probs filtradas | Activo como diagnóstico; Sigma-régimen y vol-target **apagados** | fase 4, umbrales no cumplidos |
| Score timing 0-100 legado | Contexto histórico, sin alfa OOS | IC~0, validación walk-forward |
| MC normal/t/block bootstrap/FHS | Activos (bivariado, no multiactivo) | montecarlo.csv |
| No-trade tau=5% | **Adoptado con evidencia** | turnover -43/-53%, Sharpe +0.006/+0.065 |
| DSR, bootstrap pareado+estacionario, breakeven | Activos (validación) | dsr.csv, validation.json |
| VaR/CVaR hist+param, Kupiec/Christoffersen, EVT-GPD | Activos | var_backtest.csv, risk.json |
| Atribución factorial proxy (4 factores ETF) | Descriptiva, no OOS | factor_attribution.csv |
| Ranking score + IC/ICIR | Descriptivo, IC no significativo | ranking_ic.csv |

## 3. Auditoría matemática por módulo

### 3.1 src/covariance.py

- `expected_returns`: mu = 0.3·(media diaria simple ×252) + 0.7·8% + tilt momentum
  z·2pp acotado ±4pp, clip [-2,16]%. Supuestos: media aritmética anualizada (no
  geométrica; sobreestima el crecimiento compuesto en ~sigma²/2), ancla nominal
  fija independiente de rf (con rf 4.3% el ancla implica prima 3.7pp para todo,
  incluidos SHY/TLT: distorsión conocida y documentada). Complejidad O(NT).
  Sesgo: ventana 5a alcista + universo superviviente. Sin incertidumbre de mu:
  devuelve punto, no distribución. Alternativa: priors por clase/BL (ya existen,
  apagados) y posterior con varianza (Fase II).
- `black_litterman`: Pi = delta·Sigma·w_ref con w_ref 1/N, por clase o risk
  parity (no capitalización: correcto no inventarla, pero Pi con 1/N no es
  equilibrio de mercado, es un prior disfrazado). Posterior cerrado con inversas
  explícitas `inv(tau·Sigma)`: con cond(Sigma_LW)≈1.1e3 (verificado) es estable
  hoy, pero sin Cholesky/solve el error crece con cond² en el producto
  M·(tauSigma)^-1. **Verificado**: sin views, `cov_posterior` devuelve Sigma,
  cuando la fórmula declarada Sigma+M daría (1+tau)·Sigma. Inconsistencia
  menor pero real entre docstring y código; nadie consume cov_posterior hoy
  (el robusto usa su propia Sigma_mu heurística: la incertidumbre BL no llega
  al optimizador).
- `mp_denoise_corr`: lambda+ = (1+sqrt(N/T))², eigenvalores ruido a su media,
  traza preservada antes de reescalar diagonal a 1 (congruencia positiva, PSD).
  **Verificado** PSD en datos reales; cond empeora vs LW (5.7e3 vs 1.1e3)
  porque MP no encoge la diagonal: denoising de correlación ≠ regularización.
  Supuesto MP (ruido iid, T→∞) violado por heterocedasticidad y colas.
- `garch_vols`: GARCH(1,1) MLE gaussiano por activo, Nelder-Mead, fallback EWMA.
  **Verificado (bug)**: el pronóstico usa `omega + alpha·r²_last + beta·var0`
  con var0 = varianza muestral, no la última varianza filtrada sigma²_T como en
  `fit_garch11` de montecarlo.py. Resultado: SPY 17.2% vs 17.6% correcto;
  SHY 2.23% vs 1.82% (error relativo 22% en el activo refugio). Solo afecta a
  la opción garch_denoised (apagada), pero es exactamente el tipo de
  inconsistencia entre dos implementaciones del mismo modelo que la v3 debe
  eliminar (una sola implementación GARCH compartida).
- `covariance_matrices`: LW de sklearn sobre retornos diarios ×252. EWMA
  `ewm(halflife=60).cov().xs(last)` correcto. Sin tratamiento de NaN: si la
  ventana trae NaN, LW falla o propaga; el walk-forward hace dropna previo,
  run_weekly usa ventana de estimación completa. Condición verificada:
  muestral 2.1e4, LW 1.1e3, MP 5.7e3, EWMA-denoised 1.2e4. Todas PSD.

### 3.2 src/optimize.py (+ optimize_cvxpy.py)

- `_solve` SLSQP con gradientes analíticos, chequea `res.success` y falla con
  error claro (corrección PR A). Inicio 1/N factible. Max-Sharpe y
  max-diversificación son fraccionales (cuasi-cóncavos con numerador positivo;
  con mu-rf negativo en todo el universo el objetivo deja de serlo y SLSQP
  puede parar en óptimo local sin aviso). Risk parity: objetivo normalizado
  con gradiente verificado contra diferencias finitas en su día (err ~6e-11).
- `utility`: entropía gamma=0.03 con eps=1e-10; en w=0 el gradiente vale
  gamma·(log eps+1) ≈ -0.66, finito pero artificial: la barrera entrópica real
  diverge, aquí está truncada por eps. Fuerza micro-posiciones que luego
  `apply_min_weight` poda: dos mecanismos peleando (documentado en fase 1/3).
- `_apply_caps`: proyección iterativa heurística (no euclídea). **Sonda**:
  200 vectores Dirichlet(0.3) en combined, violación máxima de topes 5.6e-16,
  0 fallos. Pero el bucle de 500 iteraciones no verifica convergencia al salir:
  si no converge, renormaliza en silencio y puede violar topes sin error.
  Riesgo bajo, fallo silencioso potencial: debe lanzar o verificar.
- `apply_min_weight`: poda y redistribuye; si la factibilidad lo exige restaura
  posiciones exentas que quedan como polvo (0,1%) sin marcar en la salida.
  HRP exento por diseño (evidencia fase 1: podarlo destruyó Sharpe 0.831→0.437).
- `equal_weight` ignora topes y min_weight: hoy factible en ambos universos
  (verificado por construcción), pero es un invariante no chequeado: si el
  universo cambia, 1/N podría violar el tope sectorial sin que nada avise.
- cvxpy: formulación convexa correcta, CLARABEL, `_psd` recorta eigenvalores
  negativos (enmascara una Sigma no-PSD en vez de reportarla). Sigma_mu del
  robusto = (1-shrink)²·Sigma/años: heurística razonable pero no es la
  posterior de ningún estimador activo (anchor8 no tiene posterior; BL sí y
  no se usa). Mean-CVaR LP correcto; target rf+2pp puede ser infactible con
  topes y entonces `_solve_cvxpy` lanza: en walk-forward eso aborta la corrida
  entera, no degrada la estrategia. NCO: intra min-var con tope 60% ad hoc,
  inter con topes lineales correctos, min_weight por post-proceso.

### 3.3 src/montecarlo.py

- MC **bivariado** (portafolio agregado + SPY), no multiactivo: no hay
  rebalanceo, costos, restricciones ni evolución de pesos dentro de la
  trayectoria; el drawdown de trayectoria no se reporta (solo distribución
  terminal por horizonte). Es la brecha principal de la Fase IV.
- Normal/t: covarianza histórica escalada a la vol del modelo; bootstrap/FHS:
  vol histórica de la ventana sin escalar. **Los métodos no comparten vol**,
  solo mu: parte de la diferencia entre métodos es diferencia de vol, no de
  forma. Verificado en salida 12m: p5 normal -5.3% vs bootstrap -4.4%.
- mu_d = mu_ann/252 aritmético y composición cumprod: la mediana simulada
  incorpora arrastre por varianza pero el mu de entrada es aritmético; mezcla
  de convenciones consistente con el resto del sistema, documentable mejor.
- t-Student: df = clip(4+6/kurtosis_exceso, 4, 30), heurística sin
  justificación de estimación; escala ajustada para igualar covarianza
  (correcto). Normal/t sin piso -100%: trayectorias con riqueza negativa
  posibles en principio (prob. despreciable a vol actual, no chequeado).
- `_recenter`: desplaza y aplica piso -99.9%, lo que rompe la igualdad de
  medias que promete si el piso muerde (no muerde con datos actuales).
- FHS: residuos z recentrados y reescalados a varianza 1 por columna (rompe
  la correlación cruzada de z solo por escala diagonal, aceptable), bloques
  pareados de 10d, reconstrucción GARCH dinámica desde sigma_next. Es el
  motor más honesto en cola (CVaR99 12m 21.5% vs normal 14.3%). Sin intervalos
  de confianza de Monte Carlo sobre los percentiles reportados: con 50k
  trayectorias el error estándar de p5 es ~0.1pp, no declarado.
- `fit_garch11` aquí sí filtra bien (ver contraste con covariance.garch_vols).

### 3.4 src/backtest.py

- Walk-forward mensual: train estrictamente anterior al rebalanceo, rf último
  ^IRX anterior, pesos derivan entre rebalanceos, costo Σ|Δw|·10bps el primer
  día del segmento. Causalidad correcta; test de invarianza ante mutación
  futura existe. Supuesto implícito: se opera al cierre del último día de
  train y se gana el retorno del primer día del segmento: factible.
- **Discrepancia de definición (verificada)**: el código define
  turnover = traded/2 (una vía) y turnover_anual = media mensual ×12, pero
  `ablation_v2.md` declara "Turnover anualizado = rotación mensual media × 12
  (Σ|Δw|)". Los valores publicados son la mitad de Σ|Δw| anual. El dashboard
  muestra "Turnover anual" sin definir la convención. No es un error de
  cálculo, es un error de documentación que afecta comparabilidad externa.
- No-trade tau: compara max|Δw| contra tau; al no operar registra el peso
  derivado como peso objetivo en weights_oos (mezcla objetivo y derivado en
  la misma serie; el stacked area del frontend los muestra sin distinguir).
- IC bootstrap pareado: bloques fijos no circulares de 21d, percentil simple
  (no studentizado ni BCa); el estacionario Politis-Romano existe como
  contraste. Ambos condicionan en la trayectoria realizada: no corrigen
  selección de estrategia ni sesgo de supervivencia.
- DSR: fórmula Bailey-López de Prado correcta en forma, pero **N=35 no refleja
  todos los ensayos** y V no corresponde a esos 35: V se estima de los Sharpe
  de las 11 estrategias de la tabla final, mientras N cuenta configuraciones
  de ablación. Quedan fuera del conteo: sleeves solo_etfs/solo_acciones,
  ventana expanding, timing (excluido a propósito y documentado), PR B CAPM
  (24 celdas), rejillas gamma/tau completas por universo, y toda la
  exploración v1 previa. Con N=100 el DSR de 1/N baja 0.992→0.988: la
  conclusión no cambia, pero el número publicado es optimista por construcción.
  Además DSR se aplica a cada estrategia como si fuera la seleccionada; el
  uso correcto es sobre el máximo seleccionado.
- Breakeven: raíz exacta sobre series brutas, bien planteado; 6 de 8
  estrategias sin raíz en [-200,200]bps (null honesto en frontend), max-Sharpe
  -90bps y agresivo -134bps (subsidio requerido). Correcto y bien comunicado.
- `regime_split`: clasifica días por tendencia SPY/VIX contemporáneos
  (descriptivo, no causal como señal; no se usa para decidir, aceptable si se
  etiqueta como descripción ex-post).

### 3.5 risk.py, timing.py, regime.py, ranking.py, stats_eda.py, data.py

- VaR histórico/paramétrico correctos; CVaR histórico con cuantil interpolado
  y media de cola ≤q (ligera inconsistencia de definición, efecto menor).
  Kupiec/Christoffersen correctos, backtest causal con ventana 756d y shift 1.
  EVT POT-GPD: MLE genpareto floc=0, fórmulas VaR/CVaR correctas, xi 0.15-0.31;
  sin intervalos de confianza de xi/beta ni diagnóstico de umbral (estabilidad
  de xi vs percentil): el VaR EVT se publica como punto sin incertidumbre.
- Atribución factorial: OLS descriptivo con pesos actuales sobre la ventana
  (no OOS, declarado), shares beta·Cov(f,r)/Var(r) suman R², pueden ser
  negativos. Factores proxy ETF correlacionados entre sí (SPY contiene XLP/XLU/
  XLE): betas inestables por multicolinealidad, sin errores estándar. No es
  atribución de alfa: no hay factores FF, ni test de alfa.
- HMM gaussiano diagonal, EM propio con forward-backward escalado, probs
  filtradas. **NaN reproducido (verificado)**: con un outlier extremo en
  features estandarizadas, una varianza colapsa al piso 1e-6, la emisión se
  anula en todos los estados, scale=0 y gamma/xi dividen por cero → probs NaN
  (RuntimeWarning en timing.py:91). Es el mecanismo plausible del CI rojo
  intermitente de smoke_timing (sospechado: no se reprodujo el caso exacto de
  CI, sí la clase de fallo). Sin piso de varianza relativo, sin reinicios
  múltiples, init por terciles de |primera feature| (log-VIX estandarizado,
  no volatilidad de retorno como dice el comentario), etiquetas por media de
  vol21 (frágiles si dos estados empatan). Refit trimestral expanding con
  warm-start: truncamiento invariante verificado por test.
- regime_covariance: Sigma_k ponderada por p filtradas con centrado en la
  media global de la ventana (no media ponderada por estado: infla Sigma_k si
  las medias por régimen difieren, sesgo conservador) y encogida 50% a la base.
  PSD por construcción. Vol targeting puede violar el tope de SHY (declarado).
- Ranking: score con pesos fijos 0.30/0.25/0.15/-0.15/-0.15 sin justificar ni
  ablacionar; IC causal correcto, t sin corrección por solapamiento de
  ventanas de score (756d) entre meses: el t publicado sobreestima precisión.
- stats_eda: Sharpe por activo mezcla retorno geométrico anualizado con vol
  aritmética; Sortino con std de solo retornos negativos (no downside
  deviation estándar); alpha aritmético ×252. EDA descriptivo, pero alimenta
  el ranking (sharpe_hist) y el dashboard: definiciones no estándar sin nota.
  `_excess_returns` usa bfill antes del primer rf: look-ahead menor y acotado
  al inicio de la serie (verificado en código).
- data.py: adjclose Yahoo (dividendos/splits incorporados por el proveedor,
  sin reconciliación con segunda fuente), caché 20h con fallback etiquetado,
  trim de cola incompleta. Panel combined: 4,275 filas 2010-2026, solo 3,521
  completas; inicio común 2013-01-02 por ABBV (META 2012-05-18). El
  walk-forward hace dropna total: la historia efectiva arranca 2013 aunque
  history_start=2010, y los activos con IPO tardía truncan a todos los demás.
  Sin volumen usado (se descarga y se ignora: la Fase VIII lo necesita), sin
  detección de cambios de ticker, deslistados ni composición point-in-time.

## 4. Errores potenciales por severidad

**Alta**
1. HMM puede producir probs NaN ante outliers/varianza colapsada (verificado
   con sonda). Riesgo operativo: corrida semanal usa el mismo test/código;
   un NaN en probs contamina score, Sigma-régimen y frontend sin fallo claro.
2. DSR con N=35 y V de otra población: subestima la penalización por
   selección múltiple; el registro de experimentos no existe, así que el
   conteo es memoria, no auditoría. Afecta la afirmación "DSR 0.992".
3. Sesgo de supervivencia no acotado en combined (28 mega-caps elegidas hoy)
   y selección retrospectiva también en etf_clean (ETFs que sobrevivieron y
   crecieron). Ninguna métrica OOS lo corrige; 1/N combined 0.978 no es
   alcanzable ex-ante. Documentado en UI, no cuantificado.

**Media**
4. covariance.garch_vols pronóstico con var0 en vez de sigma²_T filtrada
   (verificado, error hasta 22% relativo en SHY; opción apagada).
5. MC: métodos con vol distinta (normal/t escalados, bootstrap/FHS no) y sin
   IC de Monte Carlo; comparación entre métodos parcialmente confundida.
6. Definición de turnover publicada (Σ|Δw|) ≠ calculada (Σ|Δw|/2).
7. BL cov_posterior sin views ≠ fórmula declarada; incertidumbre de mu (BL o
   posterior) no consumida por el robusto, que usa heurística propia.
8. `_apply_caps` sin verificación de convergencia: fallo silencioso potencial.
9. Mean-CVaR infactible aborta la corrida completa en vez de degradar.
10. Runtime semanal ~29 min locales vs timeout 60 en Actions, con HMM
    recalculando forward sobre toda la historia cada mes (O(T²) en meses) y
    dos universos × sleeves × ventanas: margen estrecho si Yahoo tarda.

**Baja**
11. Frontend First Load 426 kB (datos inline 898 KB JSON): costo declarado,
    sin QA visual directo en navegador (pendiente honesto del rediseño).
12. Contribución al riesgo solo para moderado; SPY mensual en panel de
    riqueza; absorption ratio calculado pero no exportado (sub-panel usa
    subseñales score). Degradaciones aprobadas y rotuladas, no errores.
13. `_excess_returns` bfill inicial; Sortino/Sharpe EDA no estándar; IC t sin
    corrección por solapamiento; EVT sin IC de parámetros.

## 5. Problemas de diseño estadístico

- Data snooping: ~153 filas de ablación + sleeves + ventanas + PR B sobre la
  misma trayectoria 2016-2026; cada adopción (tau=5%, HRP exento) se decidió
  mirando ese OOS, que deja de ser OOS para la siguiente decisión. Sin nested
  walk-forward ni PBO, la probabilidad de sobreajuste de selección no se mide.
- Comparabilidad etf_clean vs combined: distinto inicio efectivo, distinta
  composición y el mismo periodo macro; comparar Sharpe entre universos no es
  comparar métodos. SPY gana en etf_clean (0.756 vs 1/N 0.595) y pierde en
  combined: el universo manda más que el optimizador.
- Una sola trayectoria histórica, dominada por un quinquenio alcista y un
  solo episodio de estrés completo (2020) en OOS: IC bootstrap anchos y
  honestos, pero la potencia para distinguir métodos es baja por diseño.
- HMM: 3 estados gaussianos diagonales sobre features correlacionadas
  (log-VIX y vol21 colineales), etiquetas por orden de vol21, sin medida de
  estabilidad de estados entre refits ni de incertidumbre de parámetros.
- mu sin incertidumbre consumible: el robusto SOCP penaliza una Sigma_mu
  heurística desconectada del estimador que produjo mu.
- Atribución factorial proxy sin inferencia: no separa alfa de beta conocida.

## 6. Calidad de datos

Yahoo única fuente, sin reconciliación; adjclose incorpora dividendos/splits
según el proveedor sin verificación cruzada; sin deslistados, sin composición
histórica de índices, sin cambios de ticker (BRK-B, META/FB), sin corporate
actions auditadas. Point-in-time imposible con esta fuente para acciones;
para ETFs el sesgo es menor pero existe (fondos cerrados/fusionados ausentes).
Validaciones actuales: outliers |r|>35%, precios no positivos, cobertura por
ticker, origen fresh/cache/fallback. No hay chequeo de saltos por split mal
ajustado, ni de volumen cero, ni de días faltantes por activo dentro del span
más allá del conteo. Conclusión honesta: el sistema no está libre de sesgo de
supervivencia y no puede estarlo con Yahoo; debe decirse así, con etf_clean
como referencia principal para juzgar métodos.

## 7. Matriz de prioridades (impacto/esfuerzo/riesgo)

| Fase v3 | Impacto | Esfuerzo | Riesgo | Prioridad |
|---|---|---|---|---|
| V Validación: registry + DSR honesto + PBO/CPCV | Alto | Medio | Bajo | **1** |
| II mu bayesiano (factores FF/Carhart, BMA, BL jerárquico, posterior) | Alto | Alto | Medio | **2** |
| VI Datos: arquitectura PIT honesta, validaciones, volumen | Alto | Medio | Bajo | **3** |
| IV MC multiactivo recursivo | Alto | Alto | Medio | 4 |
| III DCC-GARCH / copulas / Sigma-régimen | Medio | Alto | Alto | 5 |
| VIII Costos por liquidez (spread+impacto sqrt) | Medio | Medio | Bajo | 6 |
| IX Atribución factorial y alfa con inferencia | Medio | Medio | Bajo | 7 |
| VII DRO / optimización bayesiana / estabilidad | Medio | Alto | Alto | 8 |
| X Ablaciones E01-E08 | Alto (transversal) | Medio | Bajo | desde el inicio |

Antes de todo: correcciones baratas de la auditoría (HMM NaN, garch_vols,
turnover doc, _apply_caps verificación) con tests de regresión.

## 8. Plan de implementación incremental

Orden con compuertas (no avanzar con errores críticos abiertos):

0. **Correcciones de auditoría** (branch propia, PR): piso de varianza HMM +
   guarda scale>0 + test outlier; unificar GARCH (una implementación);
   verificar convergencia _apply_caps; documentar turnover una-vía en
   ablación/frontend; BL cov_posterior consistente. Gate: tests + CI verdes.
1. **Experiment registry** (`src/registry.py`, JSONL en reports/): cada
   corrida/ablación registra config hash, semilla, ventana, métricas, código
   (git SHA), incluidos fallos. DSR lee N y V del registro. Gate: reproducir
   DSR actual y mostrar el honesto lado a lado.
2. **Validación avanzada** (`src/validation.py`): purged CV con embargo,
   CPCV, PBO (CSCV), nested walk-forward para hiperparámetros. Gate: PBO del
   conjunto actual publicado aunque duela.
3. **Datos** (`src/data.py` extendido): volumen/ADV persistido, validaciones
   de saltos/splits, reporte de cobertura PIT honesto por universo. Sin
   prometer PIT de acciones con Yahoo. Gate: reporte de calidad por corrida.
4. **mu bayesiano** (`src/factors.py`, `src/bayes_mu.py`): regresiones
   factoriales CAPM/FF3/FF5/Carhart con datos de factores (descarga Ken French
   con caché y fallback documentado; si no hay red en Actions, series
   versionadas), ridge/bayesiano con shrinkage de betas, BMA por evidencia
   (BIC/Laplace) con sensibilidad, BL jerárquico con posterior completa que
   el robusto consuma. Dependencias: sin PyMC al inicio (conjugado/empirical
   Bayes basta); PyTorch no justificado. Gate: ablación E03 vs anchor8/BL.
5. **MC multiactivo recursivo** (`src/montecarlo_multi.py`): trayectorias por
   activo con dependencia (gaussiana/t/copula/bootstrap/FHS), rebalanceo con
   costos y restricciones, NAV, drawdown, CDaR, tiempo de recuperación, IC de
   MC y convergencia vs n trayectorias. Gate: E04/E05 vs MC bivariado actual.
6. **Covarianza dinámica** (`src/dcc.py`): DCC-GARCH propio con scipy (arch
   solo si aporta y pasa CI; evitar dependencia si el propio basta),
   GO-GARCH evaluado y probablemente descartado con evidencia, copulas
   gaussiana/t con tail dependence. Gate: E02 vs LW/EWMA, PSD y convergencia.
7. **Costos por liquidez** (`src/costs.py`): spread estimado, ADV, impacto
   sigma·sqrt(Q/ADV) sin calibrar si no hay datos (etiquetado), escenarios
   5/10/20/50 bps. Gate: E08, breakeven recalculado.
8. **Atribución y alfa** (`src/attribution.py`): exposiciones FF+momentum+
   quality/low-vol/carry proxies, alfa con errores HAC, estabilidad de
   betas. Gate: ¿queda alfa tras factores? Publicar sí o no.
9. **Optimización robusta/bayesiana** (`src/robust.py`): DRO elipsoidal/
   Wasserstein acotado, posterior de mu/Sigma en el objetivo, estabilidad
   ante perturbaciones y métrica de confianza de asignación (no probabilidad
   de rentabilidad). Gate: E07, dispersión de pesos vs baseline.
10. **Dashboard**: cada modelo con estado visual activo/experimental/
    descartado/sin-mejora-demostrada, fórmula, supuestos, comparación vs
    baseline y limitaciones. Solo se publica lo integrado y verificable.

Protocolo de ablación: misma descarga, semilla fija, registro obligatorio de
todo ensayo (incluidos descartados), IC pareado + corrección por múltiples
comparaciones, evaluación por régimen, y adopción solo con evidencia OOS en
ambos universos sin empeorar drawdown/turnover de forma clara. Ningún modelo
nuevo reemplaza al baseline por Sharpe puntual.
