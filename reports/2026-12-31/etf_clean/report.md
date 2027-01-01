# Informe semanal — Sistema Cuantitativo de Portafolios (universo etf_clean)

**Corte de datos:** 2026-12-31 · **Capital de referencia (ilustrativo):** $100,000 USD · **Tasa libre de riesgo:** ^IRX último valor 4.31% (serie histórica en backtest) · **Semilla:** 20261229

> Contenido educativo y de investigación. No es asesoría financiera personalizada ni una recomendación de compra/venta. Ningún rendimiento está garantizado; los rendimientos esperados son estimaciones de modelo con incertidumbre alta.

> Universo **etf_clean** (v2 fase 1): solo ETFs, sin acciones individuales; no hay sesgo de supervivencia de mega-caps ni doble exposición SPY/QQQ↔acciones, pero la elección de estos 18 ETFs también se hizo con retrospectiva.

## A. Resumen ejecutivo
Perfil moderado: 18 posiciones >1%, retorno esperado del modelo 8.3% anual, volatilidad esperada 8.5%. VaR histórico 95% a 1 día: 0.85%; CVaR 99%: 1.96%.
Monte Carlo (block bootstrap recentrado al mismo mu que normal/t, 12 meses): mediana 8.6%, p5 -5.6%, p95 23.2%, probabilidad de pérdida 16.4%, de superar a SPY 50.5%.

## B. Portafolio recomendado por perfil (modelo, no asesoría)
|     | peso   |   capital_usd |   precio |   acciones_est | ret_esperado   | vol   | contrib_riesgo   | tipo   |
|:----|:-------|--------------:|---------:|---------------:|:---------------|:------|:-----------------|:-------|
| SHY | 15.1%  |      15115.7  |    80.92 |         186.8  | 5.3%           | 2.8%  | 1.0%             | ETF    |
| DBC | 14.1%  |      14129.2  |    28.19 |         501.21 | 12.5%          | 19.2% | 19.1%            | ETF    |
| XLE | 10.0%  |       9961.74 |    62.74 |         158.78 | 16.0%          | 25.4% | 21.4%            | ETF    |
| XLV | 9.3%   |       9272.56 |   179.66 |          51.61 | 9.5%           | 15.5% | 9.7%             | ETF    |
| TIP | 6.6%   |       6622.12 |   103.46 |          64.01 | 4.3%           | 6.4%  | 2.1%             | ETF    |
| IEF | 6.1%   |       6139.46 |    89.62 |          68.51 | 3.7%           | 7.9%  | 1.6%             | ETF    |
| HYG | 5.4%   |       5423.49 |    75.58 |          71.76 | 5.5%           | 7.7%  | 3.4%             | ETF    |
| XLU | 4.4%   |       4385.4  |    42.62 |         102.9  | 7.7%           | 17.4% | 5.0%             | ETF    |
| LQD | 4.2%   |       4152.55 |   101.57 |          40.88 | 3.8%           | 8.8%  | 2.0%             | ETF    |
| GLD | 4.1%   |       4085.36 |   326.88 |          12.5  | 6.6%           | 19.6% | 4.0%             | ETF    |
| XLK | 3.7%   |       3668.37 |   162.99 |          22.51 | 11.8%          | 27.1% | 7.1%             | ETF    |
| SPY | 3.3%   |       3250.18 |   723.41 |           4.49 | 9.2%           | 17.6% | 5.1%             | ETF    |
| XLF | 3.2%   |       3183.22 |    54.9  |          57.98 | 8.3%           | 18.3% | 4.5%             | ETF    |
| EFA | 2.9%   |       2924.4  |    99.09 |          29.51 | 8.2%           | 16.8% | 4.2%             | ETF    |
| EEM | 2.9%   |       2883.36 |    56.42 |          51.11 | 8.3%           | 20.9% | 4.2%             | ETF    |
| TLT | 1.9%   |       1916.31 |    77.79 |          24.63 | 1.3%           | 15.5% | 0.9%             | ETF    |
| VNQ | 1.6%   |       1641.23 |    94.81 |          17.31 | 6.6%           | 18.8% | 2.4%             | ETF    |
| IWM | 1.2%   |       1245.29 |   259.94 |           4.79 | 8.4%           | 22.3% | 2.4%             | ETF    |

### Comparación de optimizadores y perfiles
|                                  | ret_esperado_anual   | vol_anual   |   sharpe_esperado |
|:---------------------------------|:---------------------|:------------|------------------:|
| min_varianza                     | 5.9%                 | 4.5%        |              0.35 |
| max_sharpe                       | 9.5%                 | 8.6%        |              0.61 |
| risk_parity                      | 6.4%                 | 6.3%        |              0.33 |
| hrp                              | 6.2%                 | 6.1%        |              0.31 |
| max_diversificacion              | 6.9%                 | 6.4%        |              0.41 |
| equal_weight                     | 7.6%                 | 10.1%       |              0.33 |
| perfil_conservador               | 7.0%                 | 5.7%        |              0.47 |
| perfil_moderado                  | 8.3%                 | 8.5%        |              0.47 |
| perfil_agresivo                  | 10.0%                | 11.5%       |              0.49 |
| perfil_moderado_cvxpy            | 9.1%                 | 7.9%        |              0.6  |
| robusto_moderado                 | 8.4%                 | 7.0%        |              0.59 |
| mean_cvar                        | 6.3%                 | 4.7%        |              0.43 |
| nco                              | 6.8%                 | 6.9%        |              0.37 |
| perfil_moderado_regime           | 8.3%                 | 8.5%        |              0.47 |
| perfil_moderado_voltarget        | 8.3%                 | 8.5%        |              0.47 |
| perfil_moderado_regime_voltarget | 8.3%                 | 8.5%        |              0.47 |

![Pesos](charts/weights.png)

## C. Rendimientos proyectados (Monte Carlo, 50,000 trayectorias)
Escenarios: p5 ≈ pesimista, p50 = base (mediana), p95 ≈ optimista. Son percentiles estadísticos, no límites garantizados.
|                                 | p5    | p25   | p50   | p75   | p95   | prob_perdida   | prob_superar_spy   | var95   | cvar95   |   mediana_usd |
|:--------------------------------|:------|:------|:------|:------|:------|:---------------|:-------------------|:--------|:---------|--------------:|
| ('normal', '1_mes')             | -3.3% | -1.0% | 0.7%  | 2.3%  | 4.8%  | 39.3%          | 50.1%              | 3.3%    | 4.3%     |        100678 |
| ('normal', '3_meses')           | -4.8% | -0.9% | 2.0%  | 4.9%  | 9.4%  | 32.2%          | 50.6%              | 4.8%    | 6.5%     |        101988 |
| ('normal', '6_meses')           | -5.7% | -0.0% | 4.1%  | 8.4%  | 14.8% | 25.1%          | 50.7%              | 5.7%    | 8.0%     |        104106 |
| ('normal', '12_meses')          | -5.7% | 2.3%  | 8.3%  | 14.7% | 24.5% | 17.2%          | 51.1%              | 5.7%    | 8.9%     |        108335 |
| ('t_student', '1_mes')          | -3.3% | -1.0% | 0.7%  | 2.3%  | 4.8%  | 39.0%          | 50.1%              | 3.3%    | 4.4%     |        100670 |
| ('t_student', '3_meses')        | -4.9% | -0.8% | 2.0%  | 4.9%  | 9.3%  | 31.8%          | 50.4%              | 4.9%    | 6.6%     |        101981 |
| ('t_student', '6_meses')        | -5.8% | -0.1% | 4.0%  | 8.3%  | 14.8% | 25.3%          | 50.5%              | 5.8%    | 8.1%     |        104010 |
| ('t_student', '12_meses')       | -5.7% | 2.3%  | 8.3%  | 14.6% | 24.3% | 17.4%          | 50.6%              | 5.7%    | 9.0%     |        108336 |
| ('block_bootstrap', '1_mes')    | -3.4% | -0.7% | 0.9%  | 2.3%  | 4.3%  | 35.1%          | 49.1%              | 3.4%    | 4.9%     |        100860 |
| ('block_bootstrap', '3_meses')  | -4.9% | -0.6% | 2.3%  | 4.9%  | 8.7%  | 29.4%          | 49.7%              | 4.9%    | 7.0%     |        102251 |
| ('block_bootstrap', '6_meses')  | -5.7% | 0.3%  | 4.3%  | 8.3%  | 14.0% | 23.6%          | 50.4%              | 5.7%    | 8.3%     |        104301 |
| ('block_bootstrap', '12_meses') | -5.6% | 2.6%  | 8.6%  | 14.5% | 23.2% | 16.4%          | 50.5%              | 5.6%    | 9.2%     |        108568 |
| ('fhs_garch', '1_mes')          | -3.2% | -0.6% | 0.8%  | 2.1%  | 3.9%  | 34.8%          | 46.0%              | 3.2%    | 4.9%     |        100833 |
| ('fhs_garch', '3_meses')        | -5.1% | -0.4% | 2.2%  | 4.6%  | 7.9%  | 28.0%          | 45.2%              | 5.1%    | 8.1%     |        102202 |
| ('fhs_garch', '6_meses')        | -6.4% | 0.4%  | 4.2%  | 7.8%  | 12.8% | 23.2%          | 44.4%              | 6.4%    | 10.7%    |        104237 |
| ('fhs_garch', '12_meses')       | -7.1% | 2.5%  | 8.4%  | 13.9% | 21.8% | 17.1%          | 43.6%              | 7.1%    | 13.0%    |        108389 |

![Monte Carlo](charts/montecarlo.png)

## D. Análisis de riesgo
- VaR/CVaR histórico 1d: 95% 0.85%/1.24% · 99% 1.46%/1.96%
- VaR/CVaR paramétrico (normal) 1d: 95% 0.84%/1.07% · 99% 1.21%/1.39% — subestima colas si hay kurtosis.
- Ulcer Index: 2.93 · Desviación a la baja anual: 6.3% · Tracking error vs SPY: 12.5% · Beta vs SPY: 0.37

### Estrés: pesos actuales reproducidos en crisis históricas
|                | retorno_periodo   | max_drawdown   | peor_dia   |   dias |
|:---------------|:------------------|:---------------|:-----------|-------:|
| COVID_mar_2020 | -22.2%            | -22.5%         | -6.2%      |     24 |
| Bear_2022      | -5.4%             | -11.7%         | -2.6%      |    198 |
| Caida_2018Q4   | -10.4%            | -10.8%         | -1.5%      |     59 |

![Correlaciones](charts/correlations.png)

## E. Simulaciones Monte Carlo — método
Cuatro métodos: normal multivariada, t-Student multivariada (df≈5.1 estimado por kurtosis), block bootstrap pareado (bloques de 10 días) y FHS (residuos estandarizados GARCH(1,1) remuestreados en bloques con volatilidad dinámica, fase 5), todos recentrados al mismo retorno esperado (portafolio y SPY): solo difiere la forma/dinámica, no la media. La t, el bootstrap y FHS capturan colas y clustering que la normal ignora; compara sus p5 y prob. de pérdida.

## F. Validación de modelos (walk-forward fuera de muestra)

### etf_clean_rolling (rebalanceo mensual, costos 10 bps por rotación)
|                     | cagr   | vol   |   sharpe |   sortino | max_drawdown   |   calmar | rotacion_mensual_media   | estabilidad_pesos   |   sharpe_diff_vs_ew |   ic95_lo |   ic95_hi |
|:--------------------|:-------|:------|---------:|----------:|:---------------|---------:|:-------------------------|:--------------------|--------------------:|----------:|----------:|
| min_varianza        | 3.4%   | 3.8%  |     0.42 |      0.58 | -11.0%         |     0.31 | 1.3%                     | 0.98                |               -0.18 |     -0.53 |      0.19 |
| max_sharpe          | 5.2%   | 5.8%  |     0.6  |      0.83 | -10.4%         |     0.5  | 8.6%                     | 0.92                |               -0    |     -0.39 |      0.38 |
| risk_parity         | 5.1%   | 5.7%  |     0.59 |      0.8  | -12.5%         |     0.41 | 3.3%                     | 0.96                |               -0.01 |     -0.29 |      0.23 |
| hrp                 | 4.0%   | 5.1%  |     0.43 |      0.59 | -12.1%         |     0.33 | 0.8%                     | 0.99                |               -0.16 |     -0.38 |      0.05 |
| max_diversificacion | 4.5%   | 5.1%  |     0.52 |      0.73 | -13.7%         |     0.33 | 1.4%                     | 0.98                |               -0.07 |     -0.38 |      0.23 |
| equal_weight        | 7.7%   | 10.2% |     0.6  |      0.82 | -22.7%         |     0.34 | 0.5%                     | 0.99                |                0    |      0    |      0    |
| perfil_conservador  | 5.0%   | 6.1%  |     0.52 |      0.71 | -15.1%         |     0.33 | 2.5%                     | 0.97                |               -0.07 |     -0.35 |      0.21 |
| perfil_moderado     | 6.3%   | 8.3%  |     0.56 |      0.76 | -16.8%         |     0.37 | 3.9%                     | 0.95                |               -0.04 |     -0.29 |      0.2  |
| perfil_agresivo     | 7.8%   | 10.7% |     0.59 |      0.8  | -21.6%         |     0.36 | 6.1%                     | 0.93                |               -0.01 |     -0.22 |      0.18 |
| SPY_buy_hold        | 14.0%  | 16.9% |     0.76 |      1.06 | -33.7%         |     0.42 | —                        | —                   |                0.16 |     -0.04 |      0.35 |

### etf_clean_expanding (rebalanceo mensual, costos 10 bps por rotación)
|                     | cagr   | vol   |   sharpe |   sortino | max_drawdown   |   calmar | rotacion_mensual_media   | estabilidad_pesos   |   sharpe_diff_vs_ew |   ic95_lo |   ic95_hi |
|:--------------------|:-------|:------|---------:|----------:|:---------------|---------:|:-------------------------|:--------------------|--------------------:|----------:|----------:|
| min_varianza        | 3.3%   | 3.9%  |     0.38 |      0.53 | -10.8%         |     0.3  | 0.6%                     | 0.99                |               -0.22 |     -0.62 |      0.17 |
| max_sharpe          | 5.1%   | 5.7%  |     0.57 |      0.8  | -11.2%         |     0.45 | 8.0%                     | 0.92                |               -0.02 |     -0.44 |      0.35 |
| risk_parity         | 4.1%   | 5.2%  |     0.45 |      0.61 | -13.3%         |     0.31 | 2.0%                     | 0.97                |               -0.15 |     -0.44 |      0.11 |
| hrp                 | 4.6%   | 5.4%  |     0.52 |      0.72 | -12.3%         |     0.38 | 0.5%                     | 0.99                |               -0.08 |     -0.26 |      0.11 |
| max_diversificacion | 4.4%   | 5.2%  |     0.5  |      0.69 | -14.3%         |     0.31 | 0.7%                     | 0.99                |               -0.1  |     -0.41 |      0.22 |
| equal_weight        | 7.7%   | 10.2% |     0.6  |      0.82 | -22.7%         |     0.34 | 0.5%                     | 0.99                |                0    |      0    |      0    |
| perfil_conservador  | 5.0%   | 6.1%  |     0.53 |      0.73 | -15.5%         |     0.32 | 1.8%                     | 0.98                |               -0.06 |     -0.37 |      0.24 |
| perfil_moderado     | 6.5%   | 8.1%  |     0.6  |      0.82 | -16.9%         |     0.39 | 2.8%                     | 0.97                |                0    |     -0.23 |      0.24 |
| perfil_agresivo     | 7.6%   | 10.3% |     0.59 |      0.81 | -22.5%         |     0.34 | 4.6%                     | 0.95                |               -0.01 |     -0.17 |      0.15 |
| SPY_buy_hold        | 14.0%  | 16.9% |     0.76 |      1.06 | -33.7%         |     0.42 | —                        | —                   |                0.16 |     -0.04 |      0.35 |

![Walk-forward](charts/backtest.png)

Lectura honesta: compara Sharpe y drawdown contra SPY/QQQ y equal-weight; si un optimizador no supera a lo simple fuera de muestra, su complejidad no se justifica. Columnas IC95: intervalo block bootstrap pareado de Sharpe − Sharpe(1/N); si incluye 0, la diferencia no es distinguible del ruido. Recuerda el sesgo de supervivencia del universo de acciones.

## G. Comparación semanal
Primera corrida v1: aún no hay portafolio anterior. Desde la próxima semana aquí se comparan pesos, retorno real vs esperado y desviación.

## H. Ranking de activos y clasificación
|     | ret_esperado   |   sharpe_hist | vol   | max_dd   | momentum_12_1   |   beta_spy |   corr_portafolio |   score | categoria                |
|:----|:---------------|--------------:|:------|:---------|:----------------|-----------:|------------------:|--------:|:-------------------------|
| XLE | 16.0%          |          0.14 | 27.1% | -71.3%   | 43.1%           |       1.02 |              0.72 |    0.59 | especulativo_riesgo_alto |
| XLK | 11.8%          |          0.62 | 22.5% | -33.6%   | 14.3%           |       1.2  |              0.61 |    0.56 | buen_ajustado_por_riesgo |
| XLV | 9.5%           |          0.52 | 16.2% | -28.4%   | 17.6%           |       0.74 |              0.57 |    0.54 | buen_ajustado_por_riesgo |
| SPY | 9.2%           |          0.54 | 17.1% | -33.7%   | 8.4%            |       1    |              0.75 |    0.36 | buen_ajustado_por_riesgo |
| DBC | 12.5%          |         -0.15 | 17.4% | -66.1%   | 32.2%           |       0.37 |              0.6  |    0.31 | alto_retorno_esperado    |
| XLU | 7.7%           |          0.32 | 17.4% | -36.1%   | 4.3%            |       0.58 |              0.56 |    0.07 | buen_ajustado_por_riesgo |
| HYG | 5.5%           |          0.08 | 8.1%  | -22.0%   | -0.2%           |       0.36 |              0.72 |    0.06 | defensivo                |
| EFA | 8.2%           |          0.12 | 18.3% | -34.2%   | 6.4%            |       0.92 |              0.72 |    0.05 | neutral                  |
| IWM | 8.4%           |          0.26 | 22.1% | -41.1%   | 11.8%           |       1.14 |              0.73 |    0.04 | neutral                  |
| XLF | 8.3%           |          0.33 | 21.7% | -42.9%   | 4.3%            |       1.08 |              0.65 |   -0.03 | buen_ajustado_por_riesgo |
| EEM | 8.3%           |         -0.02 | 21.8% | -39.8%   | 10.7%           |       0.99 |              0.6  |   -0.08 | neutral                  |
| TIP | 4.3%           |         -0.3  | 5.6%  | -14.5%   | -1.2%           |      -0.02 |              0.43 |   -0.08 | defensivo                |
| VNQ | 6.6%           |          0.22 | 20.2% | -42.4%   | 9.5%            |       0.86 |              0.66 |   -0.13 | neutral                  |
| LQD | 3.8%           |         -0.09 | 7.6%  | -25.0%   | -2.9%           |       0.09 |              0.48 |   -0.19 | defensivo                |
| IEF | 3.7%           |         -0.29 | 6.6%  | -23.9%   | -2.7%           |      -0.1  |              0.28 |   -0.26 | defensivo                |
| GLD | 6.6%           |          0.14 | 17.0% | -45.6%   | -17.1%          |       0.08 |              0.42 |   -0.41 | defensivo                |
| SHY | 5.3%           |         -2.18 | 1.3%  | -5.7%    | 1.2%            |      -0.01 |              0.25 |   -0.57 | defensivo                |
| TLT | 1.3%           |         -0.14 | 14.9% | -48.4%   | -5.1%           |      -0.24 |              0.25 |   -0.82 | defensivo                |

Score documentado en `src/ranking.py`; categorías por reglas explícitas. No es una lista de compra: es insumo del optimizador.

## I. Validación v2 (fase 5): DSR, costos, VaR, EVT, factores, IC
Veredictos de ablación v2 completos en `reports/ablation_v2.md`: 1/N sigue ganando en Sharpe en ambos universos y ningún default de complejidad se adoptó sin evidencia OOS (BL/cvxpy/HMM quedan como opciones; cvxpy gamma_turnover=0.02 y NCO son candidatos).

### Deflated Sharpe Ratio (N=35 configuraciones evaluadas, conteo en config.yaml)
| estrategia          |   sharpe_anual |   sr0_anual |   dsr |   psr_vs_0 |   skew |   kurtosis_exceso |   dsr_n10 |   dsr_n100 |
|:--------------------|---------------:|------------:|------:|-----------:|-------:|------------------:|----------:|-----------:|
| min_varianza        |           0.42 |         0.2 |  0.78 |       0.94 |  -0.3  |              5.96 |      0.84 |       0.74 |
| max_sharpe          |           0.6  |         0.2 |  0.93 |       0.99 |  -0.52 |              9.01 |      0.95 |       0.9  |
| risk_parity         |           0.59 |         0.2 |  0.92 |       0.98 |  -0.83 |              9.47 |      0.95 |       0.9  |
| hrp                 |           0.43 |         0.2 |  0.8  |       0.94 |  -0.74 |             10.6  |      0.85 |       0.76 |
| max_diversificacion |           0.52 |         0.2 |  0.88 |       0.97 |  -0.36 |              5.47 |      0.92 |       0.85 |
| equal_weight        |           0.6  |         0.2 |  0.92 |       0.99 |  -0.73 |             12.01 |      0.95 |       0.9  |
| perfil_conservador  |           0.52 |         0.2 |  0.88 |       0.97 |  -0.97 |             13.99 |      0.92 |       0.85 |
| perfil_moderado     |           0.56 |         0.2 |  0.9  |       0.98 |  -0.76 |             10.65 |      0.93 |       0.88 |
| perfil_agresivo     |           0.59 |         0.2 |  0.92 |       0.98 |  -0.65 |             10.39 |      0.95 |       0.9  |
| SPY_buy_hold        |           0.76 |         0.2 |  0.98 |       1    |  -0.31 |             14.2  |      0.99 |       0.97 |
DSR = prob. de que el Sharpe verdadero supere el máximo esperado por azar tras N ensayos (SR0). <0.95 no es concluyente tras selección múltiple; no corrige sesgo de supervivencia.

### Turnover anualizado y costo breakeven vs 1/N (bps/nocional)
|                     |   turnover_anual |   pct_sin_operar |   breakeven_bps_vs_ew |   sharpe_bruto |
|:--------------------|-----------------:|-----------------:|----------------------:|---------------:|
| min_varianza        |             0.16 |             0.9  |             nan       |       0.423656 |
| max_sharpe          |             1.03 |             0.46 |               9.98358 |       0.631054 |
| risk_parity         |             0.4  |             0.89 |               4.43286 |       0.602077 |
| hrp                 |             0.1  |             0.95 |             nan       |       0.436448 |
| max_diversificacion |             0.16 |             0.9  |            -130.305   |       0.530428 |
| perfil_conservador  |             0.3  |             0.83 |             -74.0541  |       0.534239 |
| perfil_moderado     |             0.47 |             0.74 |             -27.6821  |       0.568081 |
| perfil_agresivo     |             0.73 |             0.6  |               3.16886 |       0.600223 |
Breakeven negativo = ni a costo cero alcanza a 1/N en Sharpe (requeriría subsidio). Series de pesos OOS por estrategia en `weights_oos/`.

### IC95 ΔSharpe vs 1/N: bootstrap estacionario (Politis-Romano)
| estrategia          |   sharpe_diff_vs_ew |   ic95_lo_stat |   ic95_hi_stat |   p_valor_stat |
|:--------------------|--------------------:|---------------:|---------------:|---------------:|
| min_varianza        |               -0.18 |          -0.54 |           0.16 |           0.28 |
| max_sharpe          |               -0    |          -0.41 |           0.38 |           0.95 |
| risk_parity         |               -0.01 |          -0.28 |           0.23 |           0.89 |
| hrp                 |               -0.16 |          -0.37 |           0.04 |           0.1  |
| max_diversificacion |               -0.07 |          -0.39 |           0.23 |           0.61 |
| equal_weight        |                0    |           0    |           0    |           1    |
| perfil_conservador  |               -0.07 |          -0.36 |           0.21 |           0.65 |
| perfil_moderado     |               -0.04 |          -0.3  |           0.21 |           0.75 |
| perfil_agresivo     |               -0.01 |          -0.23 |           0.2  |           0.95 |
| SPY_buy_hold        |                0.16 |          -0.04 |           0.36 |           0.11 |

### Backtest de VaR causal (Kupiec / Christoffersen, OOS moderado)
|    | metodo             |   nivel |   n_pronosticos |   excepciones |   excepciones_esperadas | tasa_excepciones   |   kupiec_p |   christoffersen_p_ind |   cobertura_condicional_p |
|---:|:-------------------|--------:|----------------:|--------------:|------------------------:|:-------------------|-----------:|-----------------------:|--------------------------:|
|  0 | historico          |    0.95 |            2762 |           149 |                  138.1  | 5.4%               |       0.35 |                   0    |                      0    |
|  1 | parametrico_normal |    0.95 |            2762 |           124 |                  138.1  | 4.5%               |       0.21 |                   0    |                      0    |
|  2 | historico          |    0.99 |            2762 |            34 |                   27.62 | 1.2%               |       0.24 |                   0.01 |                      0.01 |
|  3 | parametrico_normal |    0.99 |            2762 |            59 |                   27.62 | 2.1%               |       0    |                   0    |                      0    |
Pronóstico de cada día solo con la ventana previa (sin look-ahead). p<0.05 rechaza cobertura/independencia.

### EVT POT-GPD (ventana actual, moderado): umbral 0.85% (p95), 63 excedencias, xi=0.195, beta=0.0032; VaR99 EVT 1.45% / CVaR99 EVT 1.99% vs histórico 1.46%/1.96%.

### Atribución por factores (perfil actual, descriptiva; R²=0.95, alfa anual 1.1%)
|                        | beta   | share_varianza   |
|:-----------------------|:-------|:-----------------|
| mercado_equity         | 0.24   | 37.6%            |
| duracion_bonos         | 0.19   | 6.7%             |
| commodities_energia    | 0.25   | 43.1%            |
| defensivos             | 0.07   | 7.9%             |
| idiosincratico_residuo | —      | 4.8%             |
Shares de varianza firmados (beta·Cov(f,r_p)/Var(r_p)); suman R², residuo idiosincrásico 1−R². Proxies: SPY, IEF/TLT, DBC/XLE, XLP/XLU. Pesos actuales sobre la ventana: no es atribución OOS.

### IC/ICIR del ranking (cross-sectional mensual, causal): IC medio 0.035, mediana -0.005, ICIR anualizado 0.33, t=1.25, 167 meses (2013-01-31..2026-11-30), 50% meses IC>0. Score de fin de mes vs retorno del mes siguiente, sin look-ahead; descriptivo, no alfa demostrada si t<2.

## Apéndice: diagnóstico de covarianza y EDA
|               |   condicion |   eigen_min |   eigen_max |   vol_media_implicita |
|:--------------|------------:|------------:|------------:|----------------------:|
| muestral      |     5013.13 |           0 |        0.26 |                  0.16 |
| ledoit_wolf   |      628.07 |           0 |        0.25 |                  0.16 |
| ewma          |    15329    |           0 |        0.31 |                  0.16 |
| mp_denoised   |     1868.66 |           0 |        0.25 |                  0.16 |
| ewma_denoised |     3644.95 |           0 |        0.31 |                  0.16 |

Jarque-Bera rechaza normalidad en 18/18 activos (p<0.05): las colas pesadas son la norma, de ahí t-Student y bootstrap. Tabla EDA completa en `eda.csv`.

## Limitaciones (v2)
- Rendimiento esperado = media histórica encogida + tilt momentum (default v1; Black-Litterman ablacionado sin adopción); es el insumo más frágil del sistema.
- Factores = proxies ETF (no Fama-French); GARCH univariado en FHS/híbridos (sin DCC); HMM de régimen con etiquetas frágiles calma/transición y defaults apagados tras ablación.
- Una sola trayectoria histórica OOS; DSR corrige selección múltiple, no sesgo de supervivencia ni régimen futuro.
- Datos Yahoo gratuitos, sin validación cruzada con segunda fuente.
- Sin impuestos ni restricciones de bróker; costos simplificados.
- Sesgo de supervivencia y doble exposición SPY/QQQ ↔ mega-caps en combined; etf_clean lo evita pero sus 18 ETFs también se eligieron con retrospectiva.