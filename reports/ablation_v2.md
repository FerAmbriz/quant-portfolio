# Ablación v2 — registro acumulativo

Reglas: ningún modelo reemplaza al baseline v1 sin evidencia OOS; cero look-ahead
(HMM solo probabilidades filtradas); parámetros en config.yaml + run_meta.json;
misma descarga de datos por comparación; semillas fijas (seed 20261229).

## v1_baseline (protocolo inicial, 2026-12-31)

- Código: main tras merge PR A (dab5043; contenido local f0ec7fe).
- Datos: corte 2026-12-30, Yahoo adjclose, caché snapshot; rf ^IRX 4.30%.
- Config sha256: f30353eaf2e695749bb9fcf0eac9f31d9718a4d7355017306aa8c297c25b2f2d
- Universo combined: 18 ETFs + 28 acciones. Walk-forward rodante mensual,
  costos 5+5 bps con deriva, Sharpe/Sortino con serie diaria rf.
- Turnover anualizado = rotación mensual media × 12 (Σ|Δw|).
- Posiciones >1%: pesos actuales del portafolio (weights.csv), no promedio OOS.
- IC95: block bootstrap pareado ΔSharpe vs equal_weight (1/N).

| Etapa | Estrategia | Sharpe | CAGR | Vol | MaxDD | Calmar | Turnover anual | Pos >1% | IC95 ΔSharpe vs 1/N |
|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| v1_baseline | min_varianza | 0.484 | 4.30% | 4.10% | -11.53% | 0.373 | 0.294 | 11 | [-1.016, 0.017] |
| v1_baseline | max_sharpe | 0.687 | 6.99% | 6.83% | -11.52% | 0.607 | 1.172 | 11 | [-0.861, 0.254] |
| v1_baseline | risk_parity | 0.853 | 13.79% | 13.52% | -31.97% | 0.431 | 0.346 | 42 | [-0.224, 0.067] |
| v1_baseline | hrp | 0.831 | 8.12% | 6.91% | -15.40% | 0.527 | 0.522 | 27 | [-0.307, 0.069] |
| v1_baseline | max_diversificacion | 0.862 | 7.05% | 5.41% | -13.74% | 0.514 | 0.371 | 19 | [-0.548, 0.335] |
| v1_baseline | equal_weight | 0.960 | 16.55% | 14.69% | -29.56% | 0.560 | 0.271 | 46 | [0.000, 0.000] |
| v1_baseline | perfil_conservador | 0.735 | 7.76% | 7.41% | -14.73% | 0.527 | 0.643 | 22 | [-0.562, 0.098] |
| v1_baseline | perfil_moderado | 0.777 | 10.46% | 10.57% | -20.66% | 0.506 | 0.894 | 25 | [-0.461, 0.072] |
| v1_baseline | perfil_agresivo | 0.835 | 13.87% | 13.98% | -26.25% | 0.529 | 1.072 | 26 | [-0.352, 0.068] |
| v1_baseline | SPY_buy_hold | 0.710 | 14.31% | 17.82% | -33.72% | 0.424 | — |  | [-0.431, -0.106] |
| v1_baseline | QQQ_buy_hold | 0.775 | 18.80% | 22.54% | -35.12% | 0.535 | — |  | [-0.576, 0.145] |
Lectura: 1/N gana en Sharpe (0.960); ningún ΔSharpe vs 1/N es significativo
salvo SPY/QQQ buy&hold (peores). Los optimizadores recortan vol/drawdown a
costa de CAGR. Sesgo de supervivencia del universo combined presente.

## Fase 1 — universo etf_clean + topes consolidados (2026-12-31)

- Código: rama feat/v2-rigor-matematico; config universe_mode=combined
  (principal) + weekly_universes=[combined, etf_clean]. etf_clean = 18 ETFs
  (SPY,IWM,EFA,EEM,SHY,IEF,TLT,TIP,LQD,HYG,GLD,DBC,VNQ,XLK,XLF,XLE,XLV,XLU),
  cobertura completa 2010-01-04..2026-12-30 (TIP descargado de Yahoo; resto
  caché snapshot del corte 2026-12-30).
- Topes consolidados: sector (ETF sectorial + acciones del sector) ≤40%,
  clase equity ≤95% / bonds ≤80% / long_bonds ≤50% / gold_commod ≤40%
  (holgados, no ajustados), posición mínima 1% (0 o ≥1%, post-proceso;
  cede ante factibilidad de topes). sigma_target=10% en config (fase 4).
- Ablación: misma descarga, índice común completo 2013-01-03..2026-12-30,
  OOS idéntico desde 2016-01-05 para ambos universos (equal_weight combined
  reproduce v1_baseline: Sharpe 0.960). Pos >1% = último rebalanceo OOS.
  CSV: reports/ablation_phase1.csv (`scripts/ablation_v2.py --phase 1`).

| Etapa | Estrategia | Sharpe | CAGR | Vol | MaxDD | Calmar | Turnover anual | Pos >1% (último) | IC95 ΔSharpe vs 1/N |
|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| fase1_combined_topes | min_varianza | 0.438 | 4.10% | 4.10% | -11.49% | 0.357 | 0.283 | 10 | [-1.082, -0.008] |
| fase1_combined_topes | max_sharpe | 0.667 | 6.82% | 6.79% | -11.43% | 0.597 | 1.182 | 11 | [-0.898, 0.246] |
| fase1_combined_topes | risk_parity | 0.815 | 13.16% | 13.47% | -31.97% | 0.412 | 0.354 | 44 | [-0.285, 0.045] |
| fase1_combined_topes | hrp | 0.437 | 4.62% | 5.39% | -11.10% | 0.416 | 1.263 | 18 | [-1.160, -0.045] |
| fase1_combined_topes | max_diversificacion | 0.795 | 6.60% | 5.32% | -13.66% | 0.483 | 0.380 | 19 | [-0.653, 0.301] |
| fase1_combined_topes | equal_weight | 0.960 | 16.55% | 14.69% | -29.56% | 0.560 | 0.271 | 46 | [0.000, 0.000] |
| fase1_combined_topes | perfil_conservador | 0.587 | 6.30% | 6.89% | -12.92% | 0.488 | 0.779 | 26 | [-0.836, 0.049] |
| fase1_combined_topes | perfil_moderado | 0.691 | 9.30% | 10.31% | -19.20% | 0.484 | 1.116 | 35 | [-0.612, 0.046] |
| fase1_combined_topes | perfil_agresivo | 0.802 | 13.42% | 14.07% | -25.65% | 0.523 | 1.318 | 31 | [-0.428, 0.068] |
| fase1_combined_topes | SPY_buy_hold | 0.710 | 14.31% | 17.82% | -33.72% | 0.424 | — | — | [-0.431, -0.106] |
| fase1_combined_topes | QQQ_buy_hold | 0.775 | 18.80% | 22.54% | -35.12% | 0.535 | — | — | [-0.576, 0.145] |
| fase1_etf_clean | min_varianza | 0.300 | 3.45% | 3.89% | -11.03% | 0.313 | 0.275 | 8 | [-0.754, 0.087] |
| fase1_etf_clean | max_sharpe | 0.500 | 5.37% | 6.24% | -10.75% | 0.499 | 1.365 | 8 | [-0.626, 0.325] |
| fase1_etf_clean | risk_parity | 0.636 | 5.95% | 5.72% | -12.71% | 0.468 | 0.329 | 18 | [-0.244, 0.235] |
| fase1_etf_clean | hrp | 0.300 | 3.91% | 5.64% | -13.51% | 0.290 | 0.728 | 11 | [-0.807, 0.055] |
| fase1_etf_clean | max_diversificacion | 0.462 | 4.69% | 5.22% | -13.95% | 0.336 | 0.313 | 11 | [-0.521, 0.216] |
| fase1_etf_clean | equal_weight | 0.623 | 8.64% | 10.49% | -24.02% | 0.360 | 0.199 | 18 | [0.000, 0.000] |
| fase1_etf_clean | perfil_conservador | 0.433 | 4.89% | 6.15% | -15.13% | 0.323 | 0.608 | 17 | [-0.519, 0.124] |
| fase1_etf_clean | perfil_moderado | 0.490 | 6.28% | 8.47% | -17.89% | 0.351 | 0.861 | 18 | [-0.437, 0.165] |
| fase1_etf_clean | perfil_agresivo | 0.518 | 7.65% | 10.95% | -21.33% | 0.359 | 1.060 | 18 | [-0.398, 0.170] |
| fase1_etf_clean | SPY_buy_hold | 0.710 | 14.31% | 17.82% | -33.72% | 0.424 | — | — | [-0.159, 0.308] |
| fase1_etf_clean | QQQ_buy_hold | 0.775 | 18.80% | 22.54% | -35.12% | 0.535 | — | — | [-0.269, 0.520] |

Lectura honesta fase 1:
- **etf_clean funciona como universo limpio**: 1/N Sharpe 0.623 con vol
  10.49% y MaxDD -24.02% (vs combined 1/N 0.960/14.69%/-29.56%, inflado por
  sesgo de supervivencia). Ningún optimizador supera a 1/N en Sharpe de
  forma significativa (todos los IC95 incluyen 0); risk_parity es el mejor
  punto (0.636, vol 5.72%, MaxDD -12.71%) y los perfiles recortan vol/DD a
  costa de CAGR. SPY/QQQ buy&hold ganan en CAGR con mucha más vol/DD.
- **Costo medible de topes consolidados + min_weight en combined** vs
  v1_baseline: perfil_moderado Sharpe 0.777→0.691, conservador 0.735→0.587,
  y HRP se degrada fuerte (0.831→0.437, turnover 0.522→1.263): podar
  posiciones <1% de 46 activos cada mes y redistribuir rompe la jerarquía
  HRP y genera rotación. Se mantienen por ser defaults aprobados y límites
  de riesgo (no se ajustan para ganarle a 1/N), pero queda marcado para
  fase 3: min_weight dentro del optimizador (cvxpy) en vez de post-proceso,
  y/o no-trade zones (fase 5).
- Default de universo: se queda combined como principal (comparabilidad y
  latest.json); ambos corren semanalmente. etf_clean es la referencia sin
  sesgo para juzgar métodos en fases siguientes.

## Fase 2 — mu Black-Litterman/priors + Sigma MP/EWMA-denoised (2026-12-31)

- Implementado en src/covariance.py, seleccionable en config estimation.*:
  priors por clase (rf+5/1/1.5/0.5pp), BL Pi=delta·Sigma·w_ref (delta 2.5,
  tau 0.05, w_ref equal/clase/risk-parity), views momentum 12-1 P=I,
  Q=Pi+tilt (±4pp), Omega=diag(tau·P·Sigma·P'), compresión tanh (escala
  8pp, monótona) en vez de clip 16%, denoising Marchenko-Pastur
  (lambda+=(1+sqrt(N/T))^2, traza preservada, PSD), híbridos
  EWMA/GARCH(1,1)+correlación denoised, diagnóstico PCA B·Sigma_f·B'+D.
- Criterio de adopción fijado antes de correr: cambiar defaults solo si
  perfil_moderado mejora Sharpe en AMBOS universos y el IC95 pareado vs
  baseline no muestra pérdidas claras (límite inferior > -0.10).
- Ablación: misma descarga/índice común/OOS 2016-01-05 que fase 1 (las
  filas lw_anchor8 reproducen fase 1 exactamente). Estrategias: subconjunto
  min_varianza/max_sharpe/risk_parity/hrp/perfil_moderado/equal_weight.
  CSV: reports/ablation_phase2.csv (`scripts/ablation_v2.py --phase 2`).
- IC95 ΔSharpe perfil_moderado vs lw_anchor8 (block bootstrap pareado):
  etf_clean bl_mp +0.051 [-0.168, 0.310]; etf_clean bl_ewma +0.025
  [-0.213, 0.294]; combined bl_mp +0.071 [-0.147, 0.364]; combined
  bl_ewma +0.076 [-0.151, 0.357].

| Etapa | Estrategia | Sharpe | CAGR | Vol | MaxDD | Calmar | Turnover anual | Pos >1% (último) | IC95 ΔSharpe vs 1/N |
|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| fase2_etf_clean_lw_anchor8 | min_varianza | 0.300 | 3.45% | 3.89% | -11.03% | 0.313 | 0.275 | 8 | [-0.754, 0.087] |
| fase2_etf_clean_lw_anchor8 | max_sharpe | 0.500 | 5.37% | 6.24% | -10.75% | 0.499 | 1.365 | 8 | [-0.626, 0.325] |
| fase2_etf_clean_lw_anchor8 | risk_parity | 0.636 | 5.95% | 5.72% | -12.71% | 0.468 | 0.329 | 18 | [-0.244, 0.235] |
| fase2_etf_clean_lw_anchor8 | hrp | 0.300 | 3.91% | 5.64% | -13.51% | 0.290 | 0.728 | 11 | [-0.807, 0.055] |
| fase2_etf_clean_lw_anchor8 | perfil_moderado | 0.490 | 6.28% | 8.47% | -17.89% | 0.351 | 0.861 | 18 | [-0.437, 0.165] |
| fase2_etf_clean_lw_anchor8 | equal_weight | 0.623 | 8.64% | 10.49% | -24.02% | 0.360 | 0.199 | 18 | [0.000, 0.000] |
| fase2_etf_clean_lw_anchor8 | SPY_buy_hold | 0.710 | 14.31% | 17.82% | -33.72% | 0.424 | — | — | [-0.159, 0.308] |
| fase2_etf_clean_lw_anchor8 | QQQ_buy_hold | 0.775 | 18.80% | 22.54% | -35.12% | 0.535 | — | — | [-0.269, 0.520] |
| fase2_etf_clean_bl_mp | min_varianza | 0.222 | 3.15% | 3.94% | -12.34% | 0.255 | 0.266 | 9 | [-0.858, 0.040] |
| fase2_etf_clean_bl_mp | max_sharpe | 0.571 | 11.49% | 17.82% | -35.74% | 0.322 | 2.471 | 4 | [-0.440, 0.250] |
| fase2_etf_clean_bl_mp | risk_parity | 0.684 | 6.35% | 5.88% | -13.45% | 0.472 | 0.269 | 18 | [-0.230, 0.293] |
| fase2_etf_clean_bl_mp | hrp | 0.419 | 4.60% | 5.60% | -14.76% | 0.311 | 0.680 | 6 | [-0.876, 0.404] |
| fase2_etf_clean_bl_mp | perfil_moderado | 0.541 | 6.44% | 7.84% | -20.27% | 0.318 | 0.435 | 18 | [-0.215, 0.079] |
| fase2_etf_clean_bl_mp | equal_weight | 0.623 | 8.64% | 10.49% | -24.02% | 0.360 | 0.199 | 18 | [0.000, 0.000] |
| fase2_etf_clean_bl_mp | SPY_buy_hold | 0.710 | 14.31% | 17.82% | -33.72% | 0.424 | — | — | [-0.159, 0.308] |
| fase2_etf_clean_bl_mp | QQQ_buy_hold | 0.775 | 18.80% | 22.54% | -35.12% | 0.535 | — | — | [-0.269, 0.520] |
| fase2_etf_clean_bl_ewma_denoised | min_varianza | 0.048 | 2.44% | 3.94% | -13.81% | 0.177 | 0.677 | 6 | [-1.011, -0.179] |
| fase2_etf_clean_bl_ewma_denoised | max_sharpe | 0.661 | 13.46% | 18.11% | -35.33% | 0.381 | 2.377 | 4 | [-0.355, 0.338] |
| fase2_etf_clean_bl_ewma_denoised | risk_parity | 0.641 | 6.06% | 5.84% | -13.90% | 0.436 | 0.342 | 18 | [-0.271, 0.244] |
| fase2_etf_clean_bl_ewma_denoised | hrp | 0.138 | 2.93% | 5.25% | -16.83% | 0.174 | 0.902 | 6 | [-1.091, -0.015] |
| fase2_etf_clean_bl_ewma_denoised | perfil_moderado | 0.515 | 6.21% | 7.81% | -20.03% | 0.310 | 0.520 | 18 | [-0.253, 0.043] |
| fase2_etf_clean_bl_ewma_denoised | equal_weight | 0.623 | 8.64% | 10.49% | -24.02% | 0.360 | 0.199 | 18 | [0.000, 0.000] |
| fase2_etf_clean_bl_ewma_denoised | SPY_buy_hold | 0.710 | 14.31% | 17.82% | -33.72% | 0.424 | — | — | [-0.159, 0.308] |
| fase2_etf_clean_bl_ewma_denoised | QQQ_buy_hold | 0.775 | 18.80% | 22.54% | -35.12% | 0.535 | — | — | [-0.269, 0.520] |
| fase2_combined_lw_anchor8 | min_varianza | 0.438 | 4.10% | 4.10% | -11.49% | 0.357 | 0.283 | 10 | [-1.082, -0.008] |
| fase2_combined_lw_anchor8 | max_sharpe | 0.667 | 6.82% | 6.79% | -11.43% | 0.597 | 1.182 | 11 | [-0.898, 0.246] |
| fase2_combined_lw_anchor8 | risk_parity | 0.815 | 13.16% | 13.47% | -31.97% | 0.412 | 0.354 | 44 | [-0.285, 0.045] |
| fase2_combined_lw_anchor8 | hrp | 0.437 | 4.62% | 5.39% | -11.10% | 0.416 | 1.263 | 18 | [-1.160, -0.045] |
| fase2_combined_lw_anchor8 | perfil_moderado | 0.691 | 9.30% | 10.31% | -19.20% | 0.484 | 1.116 | 35 | [-0.612, 0.046] |
| fase2_combined_lw_anchor8 | equal_weight | 0.960 | 16.55% | 14.69% | -29.56% | 0.560 | 0.271 | 46 | [0.000, 0.000] |
| fase2_combined_lw_anchor8 | SPY_buy_hold | 0.710 | 14.31% | 17.82% | -33.72% | 0.424 | — | — | [-0.431, -0.106] |
| fase2_combined_lw_anchor8 | QQQ_buy_hold | 0.775 | 18.80% | 22.54% | -35.12% | 0.535 | — | — | [-0.576, 0.145] |
| fase2_combined_bl_mp | min_varianza | 0.374 | 3.87% | 4.23% | -12.75% | 0.304 | 0.303 | 10 | [-1.148, -0.023] |
| fase2_combined_bl_mp | max_sharpe | 0.873 | 21.40% | 22.47% | -32.20% | 0.665 | 2.732 | 8 | [-0.515, 0.236] |
| fase2_combined_bl_mp | risk_parity | 0.793 | 12.84% | 13.49% | -32.29% | 0.398 | 0.364 | 34 | [-0.311, 0.035] |
| fase2_combined_bl_mp | hrp | 0.429 | 4.82% | 6.02% | -16.40% | 0.294 | 0.792 | 3 | [-1.281, 0.197] |
| fase2_combined_bl_mp | perfil_moderado | 0.762 | 9.88% | 10.00% | -24.20% | 0.408 | 0.584 | 41 | [-0.362, 0.027] |
| fase2_combined_bl_mp | equal_weight | 0.960 | 16.55% | 14.69% | -29.56% | 0.560 | 0.271 | 46 | [0.000, 0.000] |
| fase2_combined_bl_mp | SPY_buy_hold | 0.710 | 14.31% | 17.82% | -33.72% | 0.424 | — | — | [-0.431, -0.106] |
| fase2_combined_bl_mp | QQQ_buy_hold | 0.775 | 18.80% | 22.54% | -35.12% | 0.535 | — | — | [-0.576, 0.145] |
| fase2_combined_bl_ewma_denoised | min_varianza | 0.263 | 3.38% | 4.19% | -13.71% | 0.246 | 0.567 | 9 | [-1.265, -0.190] |
| fase2_combined_bl_ewma_denoised | max_sharpe | 1.005 | 24.79% | 22.22% | -31.97% | 0.776 | 2.820 | 10 | [-0.335, 0.334] |
| fase2_combined_bl_ewma_denoised | risk_parity | 0.796 | 12.71% | 13.24% | -31.76% | 0.400 | 0.481 | 32 | [-0.322, 0.058] |
| fase2_combined_bl_ewma_denoised | hrp | 0.474 | 4.98% | 5.74% | -12.72% | 0.391 | 1.295 | 3 | [-1.298, 0.233] |
| fase2_combined_bl_ewma_denoised | perfil_moderado | 0.767 | 9.87% | 9.92% | -23.15% | 0.427 | 0.760 | 42 | [-0.362, 0.005] |
| fase2_combined_bl_ewma_denoised | equal_weight | 0.960 | 16.55% | 14.69% | -29.56% | 0.560 | 0.271 | 46 | [0.000, 0.000] |
| fase2_combined_bl_ewma_denoised | SPY_buy_hold | 0.710 | 14.31% | 17.82% | -33.72% | 0.424 | — | — | [-0.431, -0.106] |
| fase2_combined_bl_ewma_denoised | QQQ_buy_hold | 0.775 | 18.80% | 22.54% | -35.12% | 0.535 | — | — | [-0.576, 0.145] |

Lectura honesta fase 2:
- **No se cambian los defaults**: mu_method=anchor8 y cov_method=
  ledoit_wolf se quedan. BL+MP y BL+EWMA mejoran el Sharpe puntual de
  perfil_moderado en ambos universos (+0.03..+0.08) y casi parten el
  turnover a la mitad, pero todos los IC95 vs baseline incluyen 0 con
  límite inferior ≈ -0.15..-0.21 (no cumple el criterio), el MaxDD
  empeora (-17.89%→-20.27% etf_clean; -19.20%→-24.20% combined) y el
  Calmar baja. Mejora sugerente, no demostrada.
- max_sharpe con mu BL se vuelve agresivo (vol 18-22%, MaxDD ≈-32..-36%,
  turnover 2.4-2.8, 4-10 posiciones): la mayor dispersión de mu BL la
  explota el optimizador; otro motivo para no adoptarlo como default sin
  el motor robusto de fase 3.
- Solo-Sigma: risk_parity etf_clean mejora leve con MP (0.636→0.684);
  min_varianza/HRP empeoran con EWMA-denoised (min_var etf_clean 0.048,
  IC vs 1/N significativamente negativo). Las vols EWMA añaden ruido de
  rotación; GARCH queda implementado como opción sin ablación propia aún.
- Las opciones v2 quedan disponibles en config para fases 3-4 (robusto/
  mean-CVaR y regímenes), donde mu BL y Sigma denoised pueden rendir
  distinto que en el optimizador SLSQP actual.

## Fase 3 — motor cvxpy, turnover, robusto/mean-CVaR/NCO (2026-12-31)

- Implementado en src/optimize_cvxpy.py (cvxpy==1.8.2, solver CLARABEL;
  wheel cp312 manylinux verificada con pip download, riesgo CI py3.12
  bajo; sin tocar workflows). Utilidad: w'mu - lam/2 w'Sigma w
  - gamma_l2||w||2^2 - gamma_turn||w-w_prev_derivado||1
  + gamma_ent*sum(entr(w)) (entropía opcional, apagada), topes
  consolidados, min_weight por selección iterativa de soporte
  re-resolviendo dentro del motor (fallback post-proceso si infactible).
  Robusto SOCP -kappa||Sigma_mu^1/2 w|| con
  Sigma_mu=(1-anchor_shrink)^2 Sigma/años_ventana, kappa=1. Mean-CVaR
  Rockafellar-Uryasev alpha=95% sobre escenarios diarios de la ventana,
  w'mu>=rf+2pp, penalización turnover escala diaria. NCO: clusters por
  correlación (k=round(sqrt(N))), intra min-var+L2, inter min-var con
  topes lineales en pesos-cluster, min_weight post-proceso.
- HRP exento de min_weight (hrp_min_weight_exempt=true; topes sí): la
  poda de polvo era el daño medido en fase 1. Perfiles sin polvo <1%.
- Rejilla PREDECLARADA en config antes de correr: gamma_turnover en
  {0, 0.005, 0.02}, gamma_l2=0.02 fijo; elección por turnover/
  estabilidad (menor turnover sin perder >0.05 Sharpe vs gamma=0 en
  ningún universo), no por Sharpe máximo ni contra 1/N.
- Ablación: misma descarga/índice/OOS 2016-01-05; perfil_moderado
  SLSQP reproduce fase 1. CSV: reports/ablation_phase3.csv
  (`scripts/ablation_v2.py --phase 3`, ~8 min: mean-CVaR LP combinado).
- IC95 ΔSharpe vs perfil_moderado SLSQP: etf_clean cvxpy_g0 -0.039
  [-0.215,0.108], g005 -0.026 [-0.200,0.116], g02 +0.031 [-0.143,0.183],
  robusto -0.037 [-0.198,0.098], mean_cvar +0.054 [-0.300,0.417],
  nco +0.056 [-0.210,0.310], hrp -0.056 [-0.304,0.215]; combined
  cvxpy_g0 -0.019 [-0.197,0.133], g005 +0.006 [-0.172,0.165],
  g02 +0.021 [-0.154,0.178], robusto -0.049 [-0.228,0.112],
  mean_cvar -0.186 [-0.612,0.249], nco +0.128 [-0.228,0.497],
  hrp +0.094 [-0.196,0.407]. Todos incluyen 0.

| Etapa | Estrategia | Sharpe | CAGR | Vol | MaxDD | Calmar | Turnover anual | Pos >1% (último) | IC95 ΔSharpe vs 1/N |
|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| fase3_etf_clean | perfil_moderado | 0.490 | 6.28% | 8.47% | -17.89% | 0.351 | 0.861 | 18 | [-0.437, 0.165] |
| fase3_etf_clean | equal_weight | 0.623 | 8.64% | 10.49% | -24.02% | 0.360 | 0.199 | 18 | [0.000, 0.000] |
| fase3_etf_clean | hrp | 0.434 | 4.57% | 5.30% | -12.72% | 0.359 | 0.277 | 18 | [-0.437, 0.036] |
| fase3_etf_clean | min_varianza | 0.300 | 3.45% | 3.89% | -11.03% | 0.313 | 0.275 | 8 | [-0.754, 0.087] |
| fase3_etf_clean | max_sharpe | 0.500 | 5.37% | 6.24% | -10.75% | 0.499 | 1.365 | 8 | [-0.626, 0.325] |
| fase3_etf_clean | risk_parity | 0.636 | 5.95% | 5.72% | -12.71% | 0.468 | 0.329 | 18 | [-0.244, 0.235] |
| fase3_etf_clean | cvxpy_g0 | 0.451 | 6.29% | 9.39% | -17.27% | 0.364 | 1.682 | 10 | [-0.614, 0.243] |
| fase3_etf_clean | cvxpy_g005 | 0.463 | 6.43% | 9.45% | -17.26% | 0.373 | 0.889 | 12 | [-0.590, 0.252] |
| fase3_etf_clean | cvxpy_g02 | 0.521 | 6.95% | 9.32% | -16.30% | 0.426 | 0.347 | 10 | [-0.509, 0.279] |
| fase3_etf_clean | robusto_moderado | 0.453 | 5.93% | 8.42% | -16.87% | 0.352 | 0.822 | 13 | [-0.598, 0.231] |
| fase3_etf_clean | mean_cvar | 0.544 | 4.51% | 4.03% | -10.80% | 0.418 | 0.305 | 7 | [-0.537, 0.352] |
| fase3_etf_clean | nco | 0.545 | 5.40% | 5.72% | -13.01% | 0.415 | 0.246 | 16 | [-0.448, 0.268] |
| fase3_etf_clean | SPY_buy_hold | 0.710 | 14.31% | 17.82% | -33.72% | 0.424 | — | — | [-0.159, 0.308] |
| fase3_etf_clean | QQQ_buy_hold | 0.775 | 18.80% | 22.54% | -35.12% | 0.535 | — | — | [-0.269, 0.520] |
| fase3_combined | perfil_moderado | 0.691 | 9.30% | 10.31% | -19.20% | 0.484 | 1.116 | 35 | [-0.612, 0.046] |
| fase3_combined | equal_weight | 0.960 | 16.55% | 14.69% | -29.56% | 0.560 | 0.271 | 46 | [0.000, 0.000] |
| fase3_combined | hrp | 0.784 | 6.86% | 5.74% | -11.57% | 0.593 | 0.505 | 20 | [-0.509, 0.118] |
| fase3_combined | min_varianza | 0.438 | 4.10% | 4.10% | -11.49% | 0.357 | 0.283 | 10 | [-1.082, -0.008] |
| fase3_combined | max_sharpe | 0.667 | 6.82% | 6.79% | -11.43% | 0.597 | 1.182 | 11 | [-0.898, 0.246] |
| fase3_combined | risk_parity | 0.815 | 13.16% | 13.47% | -31.97% | 0.412 | 0.354 | 44 | [-0.285, 0.045] |
| fase3_combined | cvxpy_g0 | 0.672 | 9.29% | 10.64% | -17.34% | 0.536 | 1.844 | 13 | [-0.738, 0.121] |
| fase3_combined | cvxpy_g005 | 0.697 | 9.60% | 10.66% | -15.44% | 0.622 | 1.000 | 13 | [-0.712, 0.137] |
| fase3_combined | cvxpy_g02 | 0.712 | 9.65% | 10.48% | -16.38% | 0.589 | 0.408 | 16 | [-0.648, 0.125] |
| fase3_combined | robusto_moderado | 0.642 | 8.25% | 9.46% | -15.11% | 0.546 | 0.913 | 14 | [-0.764, 0.094] |
| fase3_combined | mean_cvar | 0.505 | 4.48% | 4.29% | -11.55% | 0.388 | 0.338 | 8 | [-1.029, 0.068] |
| fase3_combined | nco | 0.818 | 7.32% | 6.04% | -10.45% | 0.700 | 0.608 | 20 | [-0.647, 0.325] |
| fase3_combined | SPY_buy_hold | 0.710 | 14.31% | 17.82% | -33.72% | 0.424 | — | — | [-0.431, -0.106] |
| fase3_combined | QQQ_buy_hold | 0.775 | 18.80% | 22.54% | -35.12% | 0.535 | — | — | [-0.576, 0.145] |

Lectura honesta fase 3:
- **gamma_turnover=0.02 elegido** por el criterio predeclared: turnover
  1.682->0.347 (etf_clean) y 1.844->0.408 (combined) vs gamma=0, sin
  perder Sharpe (sube en ambos). Queda como default DENTRO de las
  opciones cvxpy.
- **No se cambia el engine default** (sigue slsqp): cvxpy_g02 mejora
  Sharpe puntual en ambos universos (+0.03/+0.02), parte el turnover
  vs SLSQP (0.861->0.347; 1.116->0.408) y mejora MaxDD, pero el IC95
  vs baseline incluye 0, la vol sube (8.47%->9.32% etf_clean) y solo
  se ablacionó el perfil moderado, no conservador/agresivo. Candidato
  recomendado a default, no demostrado; engine=cvxpy queda en config.
- **HRP exento de min_weight: adoptado** (evidencia clara y mecánica):
  combined Sharpe 0.437->0.784 y turnover 1.263->0.505 (cerca del
  v1_baseline 0.831/0.522); etf_clean 0.300->0.434, turnover
  0.728->0.277, MaxDD -13.51%->-12.72%. El polvo HRP es diversificación,
  no error; los perfiles sí quedan limpios de polvo.
- NCO es el candidato más consistente tras cvxpy_g02 (Sharpe
  +0.06/+0.13 vs moderado, MaxDD -13.01%/-10.45%, turnover bajo) pero
  IC95 incluye 0: opción documentada, no default. Mean-CVaR es muy
  defensivo (vol ~4%, MaxDD ~-11% en ambos) a costa de CAGR ~4.5% y
  Sharpe mixto. Robusto kappa=1 recorta vol/MaxDD en combined pero
  pierde Sharpe en ambos: opción apagada.
- Nadie le gana a 1/N en Sharpe de forma significativa en ningún
  universo (1/N etf_clean 0.623, combined 0.960 con sesgo de
  supervivencia); los motores compran menor vol/DD/turnover.

## Fase 4 — HMM multivariado, Sigma por régimen, vol targeting (2026-12-31)

- Implementado en src/regime.py + timing.py/backtest.py/run_weekly.py:
  features causales log-VIX, vol21 SPY, momentum 63d HYG/IEF (fallback
  HYG/LQD u omitir documentado; en esta corrida no se omitió ninguna),
  pendiente TNX-IRX y absorption ratio Kritzman (ventana trailing 252d,
  top 20% eigenvalores de la correlación del panel). Estandarización
  solo con el train expanding de cada refit trimestral anclado al
  inicio; probabilidades FILTRADAS (nunca suavizadas), estados
  ordenados por vol21. Régimen (p filtradas) y contexto
  (tendencia/contrarian/estrés/estacionalidad) se reportan por
  separado; el score 0-100 queda como legado de compatibilidad.
- Sigma_t = sum_k p_k Sigma_k con Sigma_k ponderada por p filtradas
  históricas de la ventana y encogida 50% a la Sigma base; p vigente =
  último fin de mes estrictamente anterior al rebalanceo. Vol
  targeting s=min(1, sigma_target=10%/sigma_p_hat), resto a SHY
  (overlay; SHY máximo observado 0.298, sin superar el tope 35%).
- Criterio PREDECLARADO en config antes de correr: habilitar default
  solo si en AMBOS universos MaxDD mejora >=1pp o vol baja >=0.5pp,
  sin perder >0.03 Sharpe ni subir turnover >0.3 vs perfil_moderado.
- Ablación: misma descarga/índice/OOS; perfil_moderado y 1/N
  reproducen fases 1/3. CSV: reports/ablation_phase4.csv
  (`scripts/ablation_v2.py --phase 4`). IC95 ΔSharpe vs moderado:
  etf_clean regime -0.019 [-0.076,0.031], voltarget 0.000 [0,0],
  regime+voltarget -0.019; combined regime -0.033 [-0.127,0.050],
  voltarget 0.000 [-0.001,0.001], regime+voltarget -0.034.

| Etapa | Estrategia | Sharpe | CAGR | Vol | MaxDD | Calmar | Turnover anual | Pos >1% (último) | IC95 ΔSharpe vs 1/N |
|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| fase4_etf_clean | perfil_moderado | 0.490 | 6.28% | 8.47% | -17.89% | 0.351 | 0.861 | 18 | [-0.437, 0.165] |
| fase4_etf_clean | equal_weight | 0.623 | 8.64% | 10.49% | -24.02% | 0.360 | 0.199 | 18 | [0.000, 0.000] |
| fase4_etf_clean | perfil_moderado_regime | 0.471 | 6.02% | 8.25% | -17.09% | 0.352 | 1.007 | 18 | [-0.481, 0.163] |
| fase4_etf_clean | perfil_moderado_voltarget | 0.490 | 6.28% | 8.47% | -17.89% | 0.351 | 0.861 | 18 | [-0.437, 0.165] |
| fase4_etf_clean | perfil_moderado_regime_voltarget | 0.471 | 6.02% | 8.25% | -17.09% | 0.352 | 1.007 | 18 | [-0.481, 0.163] |
| fase4_etf_clean | SPY_buy_hold | 0.710 | 14.31% | 17.82% | -33.72% | 0.424 | — | — | [-0.159, 0.308] |
| fase4_etf_clean | QQQ_buy_hold | 0.775 | 18.80% | 22.54% | -35.12% | 0.535 | — | — | [-0.269, 0.520] |
| fase4_combined | perfil_moderado | 0.691 | 9.30% | 10.31% | -19.20% | 0.484 | 1.116 | 35 | [-0.612, 0.046] |
| fase4_combined | equal_weight | 0.960 | 16.55% | 14.69% | -29.56% | 0.560 | 0.271 | 46 | [0.000, 0.000] |
| fase4_combined | perfil_moderado_regime | 0.658 | 8.61% | 9.79% | -16.89% | 0.510 | 1.339 | 25 | [-0.681, 0.042] |
| fase4_combined | perfil_moderado_voltarget | 0.691 | 9.30% | 10.31% | -19.20% | 0.484 | 1.115 | 35 | [-0.611, 0.046] |
| fase4_combined | perfil_moderado_regime_voltarget | 0.657 | 8.61% | 9.79% | -16.89% | 0.509 | 1.338 | 25 | [-0.681, 0.042] |
| fase4_combined | SPY_buy_hold | 0.710 | 14.31% | 17.82% | -33.72% | 0.424 | — | — | [-0.431, -0.106] |
| fase4_combined | QQQ_buy_hold | 0.775 | 18.80% | 22.54% | -35.12% | 0.535 | — | — | [-0.576, 0.145] |

Lectura honesta fase 4:
- **No se habilita ningún default** (regime.enabled=false,
  vol_target_enabled=false): Sigma por régimen mejora MaxDD en ambos
  (-17.89%->-17.09% etf_clean; -19.20%->-16.89% combined) y baja vol
  (-0.22pp/-0.52pp) con turnover +0.15/+0.22, pero etf_clean no llega
  al umbral predeclared (DD +0.80pp <1pp, vol -0.22pp <0.5pp) y
  combined pierde 0.033 de Sharpe (>0.03). Cerca, no cumple; no se
  mueven los umbrales a posteriori. Queda como opción documentada y
  columnas extra en la corrida semanal.
- **Vol targeting con sigma_target=10% es inerte** sobre el perfil
  moderado: sigma_p_hat casi nunca supera 10% (lambda=8 ya apunta a
  esa zona), resultados idénticos al baseline en ambos universos. No
  se baja el target para fabricar efecto; con perfiles agresivos o
  sigma_target menor sí mordería (no ablacionado).
- Diagnóstico del HMM: probabilidades muy polarizadas (0/1) y estado
  transición casi nunca dominante (4 de 138 meses; medias p_calma
  0.49/p_transicion 0.03/p_estres 0.48): en la práctica 2 estados, y
  calma/transición se separan por pendiente/absorción más que por
  vol21 (medias estandarizadas -0.44 vs -0.42), así que la etiqueta
  por vol es frágil entre esos dos. Al corte 2026-12-30 p_estres=0.998
  con vol21 SPY ~20% y crédito HYG/IEF negativo: coherente con el
  cierre del año, no un artefacto evidente. Regularizar emisiones o
  reducir features queda para fase 5+, sin ajustar a posteriori aquí.
- Ojo: las p dependen del panel de absorción (combined p_estres=0.999
  al corte vs etf_clean p_transicion=0.999 en run_weekly): otra señal
  de fragilidad de etiquetas calma/transición/estrés entre paneles.
- Test de truncamiento explícito en tests/smoke_timing.py: p filtradas
  y pesos regime+voltarget en t0 idénticos corriendo hasta t1>t0.

## Fases v2 restantes
5. DSR, IC stationary bootstrap, no-trade zones, Kupiec/Christoffersen,
EVT, atribución por factores, FHS, IC/ICIR ranking.
6. Reportes/frontend v2.
