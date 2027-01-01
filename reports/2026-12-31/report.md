# Informe semanal — Sistema Cuantitativo de Portafolios (universo combined)

**Corte de datos:** 2026-12-31 · **Capital de referencia (ilustrativo):** $100,000 USD · **Tasa libre de riesgo:** ^IRX último valor 4.31% (serie histórica en backtest) · **Semilla:** 20261229

> Contenido educativo y de investigación. No es asesoría financiera personalizada ni una recomendación de compra/venta. Ningún rendimiento está garantizado; los rendimientos esperados son estimaciones de modelo con incertidumbre alta.

> ⚠️ **Sesgo de supervivencia/selección:** las acciones del universo son mega-caps y defensivas conocidas *hoy*, elegidas con retrospectiva. Eso infla los backtests frente a lo que un inversionista habría elegido en el pasado. Interpreta el walk-forward como cota optimista, no como promesa. Además SPY/QQQ ya contienen a esas mega-caps: hay doble exposición, visible en las contribuciones al riesgo.

## A. Resumen ejecutivo
Perfil moderado: 25 posiciones >1%, retorno esperado del modelo 11.7% anual, volatilidad esperada 10.1%. VaR histórico 95% a 1 día: 0.95%; CVaR 99%: 2.28%.
Monte Carlo (block bootstrap recentrado al mismo mu que normal/t, 12 meses): mediana 11.7%, p5 -4.4%, p95 29.4%, probabilidad de pérdida 11.9%, de superar a SPY 61.8%.

## B. Portafolio recomendado por perfil (modelo, no asesoría)
|       | peso   |   capital_usd |   precio |   acciones_est | ret_esperado   | vol   | contrib_riesgo   | tipo   |
|:------|:-------|--------------:|---------:|---------------:|:---------------|:------|:-----------------|:-------|
| KO    | 9.3%   |       9317.6  |    93.24 |          99.93 | 12.9%          | 16.8% | 8.8%             | Acción |
| DBC   | 8.9%   |       8941.81 |    28.19 |         317.2  | 11.4%          | 19.3% | 7.2%             | ETF    |
| JNJ   | 7.2%   |       7235.45 |   257.09 |          28.14 | 11.8%          | 18.3% | 6.8%             | Acción |
| SHY   | 7.1%   |       7136.39 |    80.92 |          88.19 | 4.8%           | 3.7%  | 0.2%             | ETF    |
| ABBV  | 6.8%   |       6780.05 |   290.78 |          23.32 | 14.2%          | 23.4% | 8.5%             | Acción |
| MRK   | 6.6%   |       6564.49 |   137.39 |          47.78 | 13.9%          | 24.4% | 8.0%             | Acción |
| WMT   | 5.5%   |       5473.04 |   123.21 |          44.42 | 12.9%          | 22.7% | 6.0%             | Acción |
| XOM   | 5.3%   |       5282.32 |   163.73 |          32.26 | 16.0%          | 26.6% | 8.5%             | Acción |
| CVX   | 4.7%   |       4745.07 |   215.87 |          21.98 | 15.5%          | 25.4% | 7.3%             | Acción |
| CSCO  | 4.7%   |       4678.37 |   134.31 |          34.83 | 14.9%          | 27.4% | 5.9%             | Acción |
| XLE   | 3.7%   |       3727.64 |    62.74 |          59.41 | 16.0%          | 25.5% | 6.2%             | ETF    |
| GLD   | 3.5%   |       3525.68 |   326.88 |          10.79 | 6.5%           | 19.7% | 1.7%             | ETF    |
| IEF   | 3.5%   |       3483.31 |    89.62 |          38.87 | 3.3%           | 8.2%  | 0.4%             | ETF    |
| COST  | 3.3%   |       3290.66 |  1051.37 |           3.13 | 12.8%          | 22.7% | 4.0%             | Acción |
| AVGO  | 3.0%   |       2953.44 |   386.85 |           7.63 | 16.0%          | 45.7% | 3.8%             | Acción |
| PG    | 2.5%   |       2489.53 |   172.63 |          14.42 | 8.7%           | 18.5% | 2.2%             | Acción |
| BRK-B | 2.3%   |       2291.92 |   587.01 |           3.9  | 10.4%          | 17.3% | 2.4%             | Acción |
| V     | 2.2%   |       2199.87 |   434.24 |           5.07 | 11.8%          | 22.4% | 2.6%             | Acción |
| LIN   | 1.7%   |       1730.38 |   499.12 |           3.47 | 10.5%          | 21.0% | 2.0%             | Acción |
| XLP   | 1.7%   |       1695.61 |    87.88 |          19.29 | 8.4%           | 14.2% | 1.7%             | ETF    |
| AAPL  | 1.4%   |       1387.09 |   337.33 |           4.11 | 12.9%          | 27.8% | 1.9%             | Acción |
| EEM   | 1.3%   |       1337.5  |    56.42 |          23.71 | 7.7%           | 21.0% | 1.1%             | ETF    |
| TLT   | 1.3%   |       1276.88 |    77.79 |          16.41 | 1.0%           | 15.7% | 0.2%             | ETF    |
| MA    | 1.3%   |       1260.27 |   663.6  |           1.9  | 10.7%          | 23.0% | 1.5%             | Acción |
| XLV   | 1.2%   |       1195.63 |   179.66 |           6.65 | 8.7%           | 15.7% | 1.3%             | ETF    |

### Comparación de optimizadores y perfiles
|                                  | ret_esperado_anual   | vol_anual   |   sharpe_esperado |
|:---------------------------------|:---------------------|:------------|------------------:|
| min_varianza                     | 6.0%                 | 4.9%        |              0.34 |
| max_sharpe                       | 10.6%                | 7.9%        |              0.8  |
| risk_parity                      | 7.8%                 | 8.0%        |              0.43 |
| hrp                              | 6.2%                 | 6.1%        |              0.3  |
| max_diversificacion              | 7.4%                 | 6.3%        |              0.48 |
| equal_weight                     | 9.5%                 | 13.0%       |              0.4  |
| perfil_conservador               | 9.1%                 | 6.8%        |              0.7  |
| perfil_moderado                  | 11.7%                | 10.1%       |              0.73 |
| perfil_agresivo                  | 13.2%                | 12.6%       |              0.71 |
| perfil_moderado_cvxpy            | 12.1%                | 9.8%        |              0.8  |
| robusto_moderado                 | 11.3%                | 8.8%        |              0.8  |
| mean_cvar                        | 6.4%                 | 5.1%        |              0.4  |
| nco                              | 7.0%                 | 7.0%        |              0.38 |
| perfil_moderado_regime           | 11.2%                | 9.4%        |              0.73 |
| perfil_moderado_voltarget        | 11.6%                | 10.0%       |              0.73 |
| perfil_moderado_regime_voltarget | 11.0%                | 9.2%        |              0.73 |

![Pesos](charts/weights.png)

## C. Rendimientos proyectados (Monte Carlo, 50,000 trayectorias)
Escenarios: p5 ≈ pesimista, p50 = base (mediana), p95 ≈ optimista. Son percentiles estadísticos, no límites garantizados.
|                                 | p5    | p25   | p50   | p75   | p95   | prob_perdida   | prob_superar_spy   | var95   | cvar95   |   mediana_usd |
|:--------------------------------|:------|:------|:------|:------|:------|:---------------|:-------------------|:--------|:---------|--------------:|
| ('normal', '1_mes')             | -3.8% | -1.0% | 0.9%  | 3.0%  | 5.9%  | 37.5%          | 53.4%              | 3.8%    | 5.0%     |        100946 |
| ('normal', '3_meses')           | -5.3% | -0.7% | 2.8%  | 6.4%  | 11.8% | 29.3%          | 56.0%              | 5.3%    | 7.3%     |        102790 |
| ('normal', '6_meses')           | -6.0% | 0.8%  | 5.8%  | 11.0% | 18.9% | 21.6%          | 58.6%              | 6.0%    | 8.8%     |        105785 |
| ('normal', '12_meses')          | -5.3% | 4.4%  | 11.9% | 19.8% | 32.1% | 13.3%          | 62.3%              | 5.3%    | 9.1%     |        111874 |
| ('t_student', '1_mes')          | -3.8% | -1.0% | 0.9%  | 2.9%  | 5.8%  | 37.1%          | 53.5%              | 3.8%    | 5.1%     |        100937 |
| ('t_student', '3_meses')        | -5.3% | -0.5% | 2.8%  | 6.3%  | 11.7% | 28.6%          | 56.1%              | 5.3%    | 7.4%     |        102815 |
| ('t_student', '6_meses')        | -6.0% | 0.8%  | 5.8%  | 10.9% | 18.9% | 21.8%          | 58.2%              | 6.0%    | 8.8%     |        105757 |
| ('t_student', '12_meses')       | -5.2% | 4.5%  | 11.9% | 19.7% | 32.0% | 13.3%          | 61.7%              | 5.2%    | 9.2%     |        111863 |
| ('block_bootstrap', '1_mes')    | -3.5% | -0.7% | 1.0%  | 2.7%  | 5.2%  | 34.2%          | 53.6%              | 3.5%    | 5.1%     |        101027 |
| ('block_bootstrap', '3_meses')  | -5.0% | -0.2% | 2.9%  | 6.0%  | 10.5% | 26.4%          | 55.8%              | 5.0%    | 7.2%     |        102927 |
| ('block_bootstrap', '6_meses')  | -5.4% | 1.2%  | 5.7%  | 10.4% | 17.3% | 19.5%          | 58.3%              | 5.4%    | 8.3%     |        105743 |
| ('block_bootstrap', '12_meses') | -4.4% | 4.9%  | 11.7% | 18.7% | 29.4% | 11.9%          | 61.8%              | 4.4%    | 8.2%     |        111675 |
| ('fhs_garch', '1_mes')          | -3.3% | -0.6% | 1.0%  | 2.6%  | 5.0%  | 33.4%          | 50.2%              | 3.3%    | 5.0%     |        101018 |
| ('fhs_garch', '3_meses')        | -4.9% | -0.0% | 3.0%  | 5.8%  | 10.1% | 25.1%          | 52.2%              | 4.9%    | 8.1%     |        102982 |
| ('fhs_garch', '6_meses')        | -5.6% | 1.6%  | 6.0%  | 10.3% | 16.8% | 18.3%          | 53.8%              | 5.6%    | 10.0%    |        105956 |
| ('fhs_garch', '12_meses')       | -5.2% | 5.2%  | 11.9% | 18.6% | 28.8% | 12.0%          | 56.7%              | 5.2%    | 11.3%    |        111915 |

![Monte Carlo](charts/montecarlo.png)

## D. Análisis de riesgo
- VaR/CVaR histórico 1d: 95% 0.95%/1.43% · 99% 1.60%/2.28%
- VaR/CVaR paramétrico (normal) 1d: 95% 1.00%/1.27% · 99% 1.44%/1.65% — subestima colas si hay kurtosis.
- Ulcer Index: 2.71 · Desviación a la baja anual: 7.4% · Tracking error vs SPY: 13.4% · Beta vs SPY: 0.38

### Estrés: pesos actuales reproducidos en crisis históricas
|                | retorno_periodo   | max_drawdown   | peor_dia   |   dias |
|:---------------|:------------------|:---------------|:-----------|-------:|
| COVID_mar_2020 | -25.8%            | -26.0%         | -7.8%      |     24 |
| Bear_2022      | 1.4%              | -12.0%         | -3.1%      |    198 |
| Caida_2018Q4   | -9.6%             | -10.5%         | -2.3%      |     59 |

![Correlaciones](charts/correlations.png)

## E. Simulaciones Monte Carlo — método
Cuatro métodos: normal multivariada, t-Student multivariada (df≈5.0 estimado por kurtosis), block bootstrap pareado (bloques de 10 días) y FHS (residuos estandarizados GARCH(1,1) remuestreados en bloques con volatilidad dinámica, fase 5), todos recentrados al mismo retorno esperado (portafolio y SPY): solo difiere la forma/dinámica, no la media. La t, el bootstrap y FHS capturan colas y clustering que la normal ignora; compara sus p5 y prob. de pérdida.

## F. Validación de modelos (walk-forward fuera de muestra)

### combinado_rolling (rebalanceo mensual, costos 10 bps por rotación)
|                     | cagr   | vol   |   sharpe |   sortino | max_drawdown   |   calmar | rotacion_mensual_media   | estabilidad_pesos   |   sharpe_diff_vs_ew |   ic95_lo |   ic95_hi |
|:--------------------|:-------|:------|---------:|----------:|:---------------|---------:|:-------------------------|:--------------------|--------------------:|----------:|----------:|
| min_varianza        | 4.7%   | 4.3%  |     0.54 |      0.77 | -11.6%         |     0.4  | 1.0%                     | 0.98                |               -0.43 |     -0.98 |      0.07 |
| max_sharpe          | 7.4%   | 6.9%  |     0.74 |      1.04 | -10.9%         |     0.68 | 7.5%                     | 0.92                |               -0.24 |     -0.81 |      0.27 |
| risk_parity         | 13.3%  | 13.7% |     0.81 |      1.13 | -32.0%         |     0.42 | 1.5%                     | 0.97                |               -0.16 |     -0.34 |      0.07 |
| hrp                 | 7.5%   | 6.2%  |     0.83 |      1.16 | -11.7%         |     0.64 | 1.0%                     | 0.98                |               -0.15 |     -0.45 |      0.12 |
| max_diversificacion | 6.9%   | 5.6%  |     0.81 |      1.15 | -13.7%         |     0.5  | 1.7%                     | 0.97                |               -0.17 |     -0.67 |      0.3  |
| equal_weight        | 17.3%  | 15.1% |     0.98 |      1.38 | -29.4%         |     0.59 | 0.7%                     | 0.98                |                0    |      0    |      0    |
| perfil_conservador  | 7.1%   | 7.1%  |     0.67 |      0.93 | -14.1%         |     0.5  | 2.5%                     | 0.97                |               -0.31 |     -0.74 |      0.11 |
| perfil_moderado     | 10.2%  | 10.6% |     0.75 |      1.05 | -19.7%         |     0.52 | 4.3%                     | 0.95                |               -0.22 |     -0.52 |      0.06 |
| perfil_agresivo     | 14.7%  | 14.4% |     0.87 |      1.21 | -25.9%         |     0.57 | 5.4%                     | 0.94                |               -0.11 |     -0.32 |      0.08 |
| SPY_buy_hold        | 14.2%  | 17.8% |     0.71 |      0.99 | -33.7%         |     0.42 | —                        | —                   |               -0.27 |     -0.45 |     -0.14 |
| QQQ_buy_hold        | 18.7%  | 22.5% |     0.77 |      1.09 | -35.1%         |     0.53 | —                        | —                   |               -0.21 |     -0.58 |      0.1  |

### combinado_expanding (rebalanceo mensual, costos 10 bps por rotación)
|                     | cagr   | vol   |   sharpe |   sortino | max_drawdown   |   calmar | rotacion_mensual_media   | estabilidad_pesos   |   sharpe_diff_vs_ew |   ic95_lo |   ic95_hi |
|:--------------------|:-------|:------|---------:|----------:|:---------------|---------:|:-------------------------|:--------------------|--------------------:|----------:|----------:|
| min_varianza        | 4.6%   | 4.4%  |     0.52 |      0.72 | -11.6%         |     0.39 | 0.8%                     | 0.99                |               -0.46 |     -1.02 |      0.07 |
| max_sharpe          | 7.6%   | 6.7%  |     0.78 |      1.12 | -13.9%         |     0.55 | 7.6%                     | 0.92                |               -0.19 |     -0.74 |      0.28 |
| risk_parity         | 15.8%  | 14.5% |     0.93 |      1.3  | -31.6%         |     0.5  | 2.2%                     | 0.96                |               -0.05 |     -0.16 |      0.1  |
| hrp                 | 7.7%   | 6.3%  |     0.84 |      1.17 | -11.5%         |     0.67 | 0.7%                     | 0.98                |               -0.14 |     -0.44 |      0.14 |
| max_diversificacion | 7.0%   | 5.5%  |     0.84 |      1.19 | -13.1%         |     0.53 | 1.0%                     | 0.98                |               -0.14 |     -0.62 |      0.34 |
| equal_weight        | 17.3%  | 15.1% |     0.98 |      1.38 | -29.4%         |     0.59 | 0.7%                     | 0.98                |                0    |      0    |      0    |
| perfil_conservador  | 7.0%   | 7.0%  |     0.67 |      0.94 | -13.7%         |     0.51 | 2.1%                     | 0.97                |               -0.3  |     -0.73 |      0.09 |
| perfil_moderado     | 12.0%  | 11.5% |     0.84 |      1.18 | -21.9%         |     0.55 | 2.8%                     | 0.96                |               -0.14 |     -0.39 |      0.1  |
| perfil_agresivo     | 17.3%  | 15.3% |     0.97 |      1.37 | -26.0%         |     0.67 | 3.5%                     | 0.95                |               -0.01 |     -0.19 |      0.14 |
| SPY_buy_hold        | 14.2%  | 17.8% |     0.71 |      0.99 | -33.7%         |     0.42 | —                        | —                   |               -0.27 |     -0.45 |     -0.14 |
| QQQ_buy_hold        | 18.7%  | 22.5% |     0.77 |      1.09 | -35.1%         |     0.53 | —                        | —                   |               -0.21 |     -0.58 |      0.1  |

### solo_etfs_rolling (rebalanceo mensual, costos 10 bps por rotación)
|                     | cagr   | vol   |   sharpe |   sortino | max_drawdown   |   calmar | rotacion_mensual_media   | estabilidad_pesos   |   sharpe_diff_vs_ew |   ic95_lo |   ic95_hi |
|:--------------------|:-------|:------|---------:|----------:|:---------------|---------:|:-------------------------|:--------------------|--------------------:|----------:|----------:|
| min_varianza        | 3.6%   | 4.1%  |     0.43 |      0.6  | -11.5%         |     0.31 | 0.8%                     | 0.99                |               -0.24 |     -0.65 |      0.16 |
| max_sharpe          | 5.6%   | 6.5%  |     0.6  |      0.83 | -10.7%         |     0.53 | 7.2%                     | 0.93                |               -0.08 |     -0.51 |      0.35 |
| risk_parity         | 8.4%   | 10.0% |     0.67 |      0.92 | -24.5%         |     0.34 | 3.7%                     | 0.96                |               -0    |     -0.22 |      0.23 |
| hrp                 | 5.0%   | 5.7%  |     0.58 |      0.79 | -12.0%         |     0.42 | 0.7%                     | 0.99                |               -0.1  |     -0.34 |      0.13 |
| max_diversificacion | 4.6%   | 5.1%  |     0.56 |      0.78 | -13.6%         |     0.34 | 1.3%                     | 0.98                |               -0.12 |     -0.49 |      0.25 |
| equal_weight        | 10.1%  | 12.8% |     0.68 |      0.94 | -28.7%         |     0.35 | 0.5%                     | 0.99                |                0    |      0    |      0    |
| perfil_conservador  | 5.6%   | 6.5%  |     0.59 |      0.8  | -13.8%         |     0.41 | 2.9%                     | 0.97                |               -0.08 |     -0.42 |      0.24 |
| perfil_moderado     | 7.2%   | 9.1%  |     0.61 |      0.84 | -17.7%         |     0.41 | 4.2%                     | 0.95                |               -0.06 |     -0.33 |      0.19 |
| perfil_agresivo     | 8.7%   | 11.7% |     0.61 |      0.84 | -22.5%         |     0.38 | 6.2%                     | 0.93                |               -0.06 |     -0.29 |      0.14 |
| SPY_buy_hold        | 14.0%  | 16.9% |     0.76 |      1.06 | -33.7%         |     0.42 | —                        | —                   |                0.08 |     -0.07 |      0.21 |
| QQQ_buy_hold        | 18.9%  | 21.1% |     0.84 |      1.19 | -35.1%         |     0.54 | —                        | —                   |                0.16 |     -0.14 |      0.43 |

### solo_etfs_expanding (rebalanceo mensual, costos 10 bps por rotación)
|                     | cagr   | vol   |   sharpe |   sortino | max_drawdown   |   calmar | rotacion_mensual_media   | estabilidad_pesos   |   sharpe_diff_vs_ew |   ic95_lo |   ic95_hi |
|:--------------------|:-------|:------|---------:|----------:|:---------------|---------:|:-------------------------|:--------------------|--------------------:|----------:|----------:|
| min_varianza        | 3.7%   | 4.2%  |     0.46 |      0.63 | -11.2%         |     0.33 | 0.6%                     | 0.99                |               -0.22 |     -0.67 |      0.22 |
| max_sharpe          | 5.7%   | 6.4%  |     0.62 |      0.86 | -11.4%         |     0.5  | 7.3%                     | 0.93                |               -0.06 |     -0.52 |      0.37 |
| risk_parity         | 10.7%  | 12.4% |     0.73 |      1.02 | -27.9%         |     0.38 | 0.8%                     | 0.98                |                0.06 |     -0.04 |      0.16 |
| hrp                 | 5.2%   | 5.8%  |     0.6  |      0.82 | -11.4%         |     0.46 | 0.6%                     | 0.99                |               -0.08 |     -0.32 |      0.16 |
| max_diversificacion | 4.4%   | 5.2%  |     0.51 |      0.7  | -14.1%         |     0.31 | 0.7%                     | 0.99                |               -0.17 |     -0.55 |      0.19 |
| equal_weight        | 10.1%  | 12.8% |     0.68 |      0.94 | -28.7%         |     0.35 | 0.5%                     | 0.99                |                0    |      0    |      0    |
| perfil_conservador  | 5.7%   | 6.3%  |     0.63 |      0.86 | -15.2%         |     0.38 | 1.8%                     | 0.98                |               -0.05 |     -0.41 |      0.3  |
| perfil_moderado     | 7.9%   | 8.8%  |     0.7  |      0.98 | -16.5%         |     0.48 | 3.1%                     | 0.96                |                0.03 |     -0.24 |      0.29 |
| perfil_agresivo     | 9.5%   | 11.4% |     0.69 |      0.96 | -23.5%         |     0.4  | 4.3%                     | 0.95                |                0.02 |     -0.16 |      0.19 |
| SPY_buy_hold        | 14.0%  | 16.9% |     0.76 |      1.06 | -33.7%         |     0.42 | —                        | —                   |                0.08 |     -0.07 |      0.21 |
| QQQ_buy_hold        | 18.9%  | 21.1% |     0.84 |      1.19 | -35.1%         |     0.54 | —                        | —                   |                0.16 |     -0.14 |      0.43 |

### solo_acciones_rolling (rebalanceo mensual, costos 10 bps por rotación)
|                     | cagr   | vol   |   sharpe |   sortino | max_drawdown   |   calmar | rotacion_mensual_media   | estabilidad_pesos   |   sharpe_diff_vs_ew |   ic95_lo |   ic95_hi |
|:--------------------|:-------|:------|---------:|----------:|:---------------|---------:|:-------------------------|:--------------------|--------------------:|----------:|----------:|
| min_varianza        | 13.4%  | 14.3% |     0.79 |      1.11 | -31.5%         |     0.43 | 2.9%                     | 0.96                |               -0.27 |     -0.61 |      0.08 |
| max_sharpe          | 14.5%  | 16.5% |     0.76 |      1.07 | -30.4%         |     0.48 | 16.8%                    | 0.83                |               -0.3  |     -0.57 |     -0.07 |
| risk_parity         | 19.4%  | 15.9% |     1.05 |      1.49 | -29.5%         |     0.66 | 0.7%                     | 0.98                |               -0.01 |     -0.09 |      0.09 |
| hrp                 | 17.3%  | 15.4% |     0.97 |      1.38 | -31.1%         |     0.56 | 1.4%                     | 0.97                |               -0.09 |     -0.27 |      0.1  |
| max_diversificacion | 22.2%  | 15.6% |     1.22 |      1.73 | -30.1%         |     0.74 | 3.0%                     | 0.96                |                0.16 |     -0.06 |      0.4  |
| equal_weight        | 20.7%  | 17.0% |     1.06 |      1.51 | -30.4%         |     0.68 | 0.7%                     | 0.98                |                0    |      0    |      0    |
| perfil_conservador  | 14.3%  | 14.6% |     0.83 |      1.17 | -29.2%         |     0.49 | 3.1%                     | 0.96                |               -0.23 |     -0.49 |      0.05 |
| perfil_moderado     | 15.9%  | 15.3% |     0.89 |      1.26 | -28.6%         |     0.56 | 4.2%                     | 0.95                |               -0.17 |     -0.37 |      0.05 |
| perfil_agresivo     | 17.6%  | 16.6% |     0.92 |      1.31 | -28.7%         |     0.61 | 5.0%                     | 0.94                |               -0.14 |     -0.3  |      0.01 |
| SPY_buy_hold        | 14.2%  | 17.8% |     0.71 |      0.99 | -33.7%         |     0.42 | —                        | —                   |               -0.35 |     -0.53 |     -0.2  |
| QQQ_buy_hold        | 18.7%  | 22.5% |     0.77 |      1.09 | -35.1%         |     0.53 | —                        | —                   |               -0.29 |     -0.65 |     -0    |

### solo_acciones_expanding (rebalanceo mensual, costos 10 bps por rotación)
|                     | cagr   | vol   |   sharpe |   sortino | max_drawdown   |   calmar | rotacion_mensual_media   | estabilidad_pesos   |   sharpe_diff_vs_ew |   ic95_lo |   ic95_hi |
|:--------------------|:-------|:------|---------:|----------:|:---------------|---------:|:-------------------------|:--------------------|--------------------:|----------:|----------:|
| min_varianza        | 15.2%  | 14.3% |     0.9  |      1.29 | -28.6%         |     0.53 | 1.2%                     | 0.98                |               -0.16 |     -0.51 |      0.22 |
| max_sharpe          | 17.7%  | 17.4% |     0.89 |      1.26 | -28.6%         |     0.62 | 13.7%                    | 0.86                |               -0.17 |     -0.45 |      0.06 |
| risk_parity         | 19.6%  | 16.0% |     1.06 |      1.5  | -29.5%         |     0.66 | 0.7%                     | 0.98                |               -0    |     -0.07 |      0.08 |
| hrp                 | 17.7%  | 15.3% |     1    |      1.42 | -29.7%         |     0.6  | 0.7%                     | 0.98                |               -0.06 |     -0.21 |      0.1  |
| max_diversificacion | 22.9%  | 16.0% |     1.23 |      1.74 | -28.4%         |     0.8  | 1.5%                     | 0.97                |                0.17 |     -0    |      0.33 |
| equal_weight        | 20.7%  | 17.0% |     1.06 |      1.51 | -30.4%         |     0.68 | 0.7%                     | 0.98                |                0    |      0    |      0    |
| perfil_conservador  | 16.2%  | 14.7% |     0.93 |      1.33 | -27.2%         |     0.59 | 1.6%                     | 0.97                |               -0.12 |     -0.39 |      0.14 |
| perfil_moderado     | 17.8%  | 15.6% |     0.98 |      1.38 | -28.2%         |     0.63 | 2.2%                     | 0.96                |               -0.08 |     -0.25 |      0.1  |
| perfil_agresivo     | 20.3%  | 17.5% |     1.01 |      1.44 | -29.9%         |     0.68 | 2.8%                     | 0.96                |               -0.05 |     -0.16 |      0.06 |
| SPY_buy_hold        | 14.2%  | 17.8% |     0.71 |      0.99 | -33.7%         |     0.42 | —                        | —                   |               -0.35 |     -0.53 |     -0.2  |
| QQQ_buy_hold        | 18.7%  | 22.5% |     0.77 |      1.09 | -35.1%         |     0.53 | —                        | —                   |               -0.29 |     -0.65 |     -0    |

![Walk-forward](charts/backtest.png)

Lectura honesta: compara Sharpe y drawdown contra SPY/QQQ y equal-weight; si un optimizador no supera a lo simple fuera de muestra, su complejidad no se justifica. Columnas IC95: intervalo block bootstrap pareado de Sharpe − Sharpe(1/N); si incluye 0, la diferencia no es distinguible del ruido. Recuerda el sesgo de supervivencia del universo de acciones.

## G. Comparación semanal
Primera corrida v1: aún no hay portafolio anterior. Desde la próxima semana aquí se comparan pesos, retorno real vs esperado y desviación.

## H. Ranking de activos y clasificación
|       | ret_esperado   |   sharpe_hist | vol   | max_dd   | momentum_12_1   |   beta_spy |   corr_portafolio |   score | categoria                |
|:------|:---------------|--------------:|:------|:---------|:----------------|-----------:|------------------:|--------:|:-------------------------|
| COST  | 12.8%          |          0.83 | 20.3% | -31.4%   | 28.7%           |       0.65 |              0.54 |    0.84 | buen_ajustado_por_riesgo |
| KO    | 12.9%          |          0.36 | 17.2% | -37.0%   | 37.5%           |       0.52 |              0.57 |    0.67 | defensivo                |
| JNJ   | 11.8%          |          0.43 | 17.2% | -27.4%   | 31.2%           |       0.49 |              0.52 |    0.67 | defensivo                |
| ABBV  | 14.2%          |          0.64 | 26.2% | -45.1%   | 27.7%           |       0.65 |              0.54 |    0.57 | buen_ajustado_por_riesgo |
| MRK   | 13.9%          |          0.35 | 22.0% | -43.4%   | 35.8%           |       0.58 |              0.51 |    0.57 | alto_retorno_esperado    |
| AAPL  | 12.9%          |          0.79 | 28.0% | -43.8%   | 29.1%           |       1.1  |              0.51 |    0.55 | buen_ajustado_por_riesgo |
| CVX   | 15.5%          |          0.23 | 26.6% | -55.8%   | 45.4%           |       0.91 |              0.62 |    0.5  | alto_retorno_esperado    |
| WMT   | 12.9%          |          0.5  | 20.0% | -36.4%   | 14.5%           |       0.48 |              0.5  |    0.48 | defensivo                |
| CSCO  | 14.9%          |          0.34 | 26.8% | -49.8%   | 33.8%           |       1.01 |              0.47 |    0.47 | alto_retorno_esperado    |
| V     | 11.8%          |          0.64 | 24.7% | -36.4%   | 21.1%           |       0.98 |              0.54 |    0.45 | buen_ajustado_por_riesgo |
| XOM   | 16.0%          |          0.19 | 25.1% | -62.4%   | 37.5%           |       0.79 |              0.61 |    0.41 | alto_retorno_esperado    |
| XLK   | 11.0%          |          0.62 | 22.5% | -33.6%   | 14.3%           |       1.2  |              0.43 |    0.39 | buen_ajustado_por_riesgo |
| XLP   | 8.4%           |          0.43 | 13.9% | -24.5%   | 18.1%           |       0.55 |              0.72 |    0.37 | defensivo                |
| BRK-B | 10.4%          |          0.49 | 19.2% | -29.6%   | 13.9%           |       0.83 |              0.62 |    0.37 | neutral                  |
| LIN   | 10.5%          |          0.43 | 21.1% | -32.6%   | 23.5%           |       0.85 |              0.55 |    0.36 | neutral                  |
| XLV   | 8.7%           |          0.52 | 16.2% | -28.4%   | 17.6%           |       0.74 |              0.72 |    0.35 | neutral                  |
| AVGO  | 16.0%          |          0.92 | 38.8% | -48.3%   | -1.7%           |       1.41 |              0.29 |    0.32 | diversificador           |
| XLE   | 16.0%          |          0.14 | 27.1% | -71.3%   | 43.1%           |       1.02 |              0.67 |    0.3  | alto_retorno_esperado    |
| PG    | 8.7%           |          0.3  | 17.4% | -25.5%   | 22.9%           |       0.48 |              0.49 |    0.29 | defensivo                |
| QQQ   | 9.3%           |          0.65 | 20.9% | -35.1%   | 8.5%            |       1.13 |              0.49 |    0.24 | buen_ajustado_por_riesgo |

Score documentado en `src/ranking.py`; categorías por reglas explícitas. No es una lista de compra: es insumo del optimizador.

## I. Validación v2 (fase 5): DSR, costos, VaR, EVT, factores, IC
Veredictos de ablación v2 completos en `reports/ablation_v2.md`: 1/N sigue ganando en Sharpe en ambos universos y ningún default de complejidad se adoptó sin evidencia OOS (BL/cvxpy/HMM quedan como opciones; cvxpy gamma_turnover=0.02 y NCO son candidatos).

### Deflated Sharpe Ratio (N=35 configuraciones evaluadas, conteo en config.yaml)
| estrategia          |   sharpe_anual |   sr0_anual |   dsr |   psr_vs_0 |   skew |   kurtosis_exceso |   dsr_n10 |   dsr_n100 |
|:--------------------|---------------:|------------:|------:|-----------:|-------:|------------------:|----------:|-----------:|
| min_varianza        |           0.54 |        0.24 |  0.84 |       0.96 |  -0.21 |              4.64 |      0.89 |       0.81 |
| max_sharpe          |           0.74 |        0.24 |  0.95 |       0.99 |  -0.36 |              8.11 |      0.97 |       0.93 |
| risk_parity         |           0.81 |        0.24 |  0.97 |       1    |  -0.84 |             28.94 |      0.98 |       0.96 |
| hrp                 |           0.83 |        0.24 |  0.97 |       1    |  -0.53 |             12.92 |      0.98 |       0.96 |
| max_diversificacion |           0.81 |        0.24 |  0.97 |       1    |  -0.16 |              6.38 |      0.98 |       0.96 |
| equal_weight        |           0.98 |        0.24 |  0.99 |       1    |  -0.47 |             18.24 |      1    |       0.99 |
| perfil_conservador  |           0.67 |        0.24 |  0.92 |       0.99 |  -0.72 |             14.35 |      0.95 |       0.9  |
| perfil_moderado     |           0.75 |        0.24 |  0.95 |       0.99 |  -0.62 |             16.14 |      0.97 |       0.94 |
| perfil_agresivo     |           0.87 |        0.24 |  0.98 |       1    |  -0.48 |             17.33 |      0.99 |       0.97 |
| SPY_buy_hold        |           0.71 |        0.24 |  0.94 |       0.99 |  -0.3  |             14.14 |      0.96 |       0.92 |
| QQQ_buy_hold        |           0.77 |        0.24 |  0.96 |       0.99 |  -0.19 |              7.16 |      0.97 |       0.95 |
DSR = prob. de que el Sharpe verdadero supere el máximo esperado por azar tras N ensayos (SR0). <0.95 no es concluyente tras selección múltiple; no corrige sesgo de supervivencia.

### Turnover anualizado y costo breakeven vs 1/N (bps/nocional)
|                     |   turnover_anual |   pct_sin_operar |   breakeven_bps_vs_ew |   sharpe_bruto |
|:--------------------|-----------------:|-----------------:|----------------------:|---------------:|
| min_varianza        |             0.13 |             0.93 |               nan     |       0.550874 |
| max_sharpe          |             0.9  |             0.61 |               -90.134 |       0.761441 |
| risk_parity         |             0.18 |             0.93 |               nan     |       0.817334 |
| hrp                 |             0.12 |             0.95 |               nan     |       0.830338 |
| max_diversificacion |             0.21 |             0.91 |               nan     |       0.818791 |
| perfil_conservador  |             0.3  |             0.88 |               nan     |       0.678805 |
| perfil_moderado     |             0.52 |             0.81 |               nan     |       0.763195 |
| perfil_agresivo     |             0.65 |             0.77 |              -133.759 |       0.874999 |
Breakeven negativo = ni a costo cero alcanza a 1/N en Sharpe (requeriría subsidio). Series de pesos OOS por estrategia en `weights_oos/`.

### IC95 ΔSharpe vs 1/N: bootstrap estacionario (Politis-Romano)
| estrategia          |   sharpe_diff_vs_ew |   ic95_lo_stat |   ic95_hi_stat |   p_valor_stat |
|:--------------------|--------------------:|---------------:|---------------:|---------------:|
| min_varianza        |               -0.43 |          -1.01 |           0.05 |           0.08 |
| max_sharpe          |               -0.24 |          -0.83 |           0.28 |           0.34 |
| risk_parity         |               -0.16 |          -0.33 |           0.06 |           0.15 |
| hrp                 |               -0.15 |          -0.46 |           0.12 |           0.28 |
| max_diversificacion |               -0.17 |          -0.65 |           0.3  |           0.47 |
| equal_weight        |                0    |           0    |           0    |           1    |
| perfil_conservador  |               -0.31 |          -0.75 |           0.11 |           0.14 |
| perfil_moderado     |               -0.22 |          -0.55 |           0.06 |           0.11 |
| perfil_agresivo     |               -0.11 |          -0.33 |           0.08 |           0.27 |
| SPY_buy_hold        |               -0.27 |          -0.45 |          -0.12 |           0    |
| QQQ_buy_hold        |               -0.21 |          -0.57 |           0.09 |           0.2  |

### Backtest de VaR causal (Kupiec / Christoffersen, OOS moderado)
|    | metodo             |   nivel |   n_pronosticos |   excepciones |   excepciones_esperadas | tasa_excepciones   |   kupiec_p |   christoffersen_p_ind |   cobertura_condicional_p |
|---:|:-------------------|--------:|----------------:|--------------:|------------------------:|:-------------------|-----------:|-----------------------:|--------------------------:|
|  0 | historico          |    0.95 |            2008 |            91 |                  100.4  | 4.5%               |       0.33 |                   0.03 |                      0.05 |
|  1 | parametrico_normal |    0.95 |            2008 |            70 |                  100.4  | 3.5%               |       0    |                   0    |                      0    |
|  2 | historico          |    0.99 |            2008 |            23 |                   20.08 | 1.1%               |       0.52 |                   0.03 |                      0.07 |
|  3 | parametrico_normal |    0.99 |            2008 |            32 |                   20.08 | 1.6%               |       0.01 |                   0.01 |                      0    |
Pronóstico de cada día solo con la ventana previa (sin look-ahead). p<0.05 rechaza cobertura/independencia.

### EVT POT-GPD (ventana actual, moderado): umbral 0.95% (p95), 63 excedencias, xi=0.176, beta=0.0039; VaR99 EVT 1.68% / CVaR99 EVT 2.31% vs histórico 1.60%/2.28%.

### Atribución por factores (perfil actual, descriptiva; R²=0.80, alfa anual 7.4%)
|                        | beta   | share_varianza   |
|:-----------------------|:-------|:-----------------|
| mercado_equity         | 0.17   | 19.2%            |
| duracion_bonos         | 0.03   | 0.4%             |
| commodities_energia    | 0.22   | 27.3%            |
| defensivos             | 0.34   | 33.2%            |
| idiosincratico_residuo | —      | 19.9%            |
Shares de varianza firmados (beta·Cov(f,r_p)/Var(r_p)); suman R², residuo idiosincrásico 1−R². Proxies: SPY, IEF/TLT, DBC/XLE, XLP/XLU. Pesos actuales sobre la ventana: no es atribución OOS.

### IC/ICIR del ranking (cross-sectional mensual, causal): IC medio -0.005, mediana 0.026, ICIR anualizado -0.07, t=-0.23, 131 meses (2016-01-29..2026-11-30), 55% meses IC>0. Score de fin de mes vs retorno del mes siguiente, sin look-ahead; descriptivo, no alfa demostrada si t<2.

## Apéndice: diagnóstico de covarianza y EDA
|               |   condicion |   eigen_min |   eigen_max |   vol_media_implicita |
|:--------------|------------:|------------:|------------:|----------------------:|
| muestral      |    21454.8  |           0 |        1.07 |                  0.23 |
| ledoit_wolf   |     1072.19 |           0 |        1.06 |                  0.24 |
| ewma          |    66400.4  |           0 |        1.2  |                  0.25 |
| mp_denoised   |     5665.44 |           0 |        1.09 |                  0.23 |
| ewma_denoised |    11508.6  |           0 |        1.4  |                  0.25 |

Jarque-Bera rechaza normalidad en 46/46 activos (p<0.05): las colas pesadas son la norma, de ahí t-Student y bootstrap. Tabla EDA completa en `eda.csv`.

## Limitaciones (v2)
- Rendimiento esperado = media histórica encogida + tilt momentum (default v1; Black-Litterman ablacionado sin adopción); es el insumo más frágil del sistema.
- Factores = proxies ETF (no Fama-French); GARCH univariado en FHS/híbridos (sin DCC); HMM de régimen con etiquetas frágiles calma/transición y defaults apagados tras ablación.
- Una sola trayectoria histórica OOS; DSR corrige selección múltiple, no sesgo de supervivencia ni régimen futuro.
- Datos Yahoo gratuitos, sin validación cruzada con segunda fuente.
- Sin impuestos ni restricciones de bróker; costos simplificados.
- Sesgo de supervivencia y doble exposición SPY/QQQ ↔ mega-caps en combined; etf_clean lo evita pero sus 18 ETFs también se eligieron con retrospectiva.