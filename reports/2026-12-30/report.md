# Informe semanal — Sistema Cuantitativo de Portafolios (v1)

**Corte de datos:** 2026-12-30 · **Capital de referencia (ilustrativo):** $100,000 USD · **Tasa libre de riesgo:** ^IRX último valor 4.30% (serie histórica en backtest) · **Semilla:** 20261229

> Contenido educativo y de investigación. No es asesoría financiera personalizada ni una recomendación de compra/venta. Ningún rendimiento está garantizado; los rendimientos esperados son estimaciones de modelo con incertidumbre alta.

> ⚠️ **Sesgo de supervivencia/selección:** las acciones del universo son mega-caps y defensivas conocidas *hoy*, elegidas con retrospectiva. Eso infla los backtests frente a lo que un inversionista habría elegido en el pasado. Interpreta el walk-forward como cota optimista, no como promesa. Además SPY/QQQ ya contienen a esas mega-caps: hay doble exposición, visible en las contribuciones al riesgo.

## A. Resumen ejecutivo
Perfil moderado: 25 posiciones >1%, retorno esperado del modelo 11.4% anual, volatilidad esperada 10.4%. VaR histórico 95% a 1 día: 0.95%; CVaR 99%: 2.43%.
Monte Carlo (block bootstrap recentrado al mismo mu que normal/t, 12 meses): mediana 11.2%, p5 -5.1%, p95 28.9%, probabilidad de pérdida 13.3%, de superar a SPY 63.6%.

## B. Portafolio recomendado por perfil (modelo, no asesoría)
|       | peso   |   capital_usd |   precio |   acciones_est | ret_esperado   | vol   | contrib_riesgo   | tipo   |
|:------|:-------|--------------:|---------:|---------------:|:---------------|:------|:-----------------|:-------|
| KO    | 8.5%   |       8504.61 |    94.18 |          90.31 | 13.2%          | 16.8% | 7.5%             | Acción |
| DBC   | 7.3%   |       7303.46 |    27.49 |         265.73 | 11.1%          | 19.3% | 5.1%             | ETF    |
| JNJ   | 6.6%   |       6560.4  |   258.23 |          25.41 | 12.1%          | 18.3% | 5.6%             | Acción |
| ABBV  | 6.2%   |       6229.4  |   292.37 |          21.31 | 14.6%          | 23.4% | 7.2%             | Acción |
| SHY   | 6.2%   |       6204.22 |    81.18 |          76.43 | 4.9%           | 3.7%  | 0.2%             | ETF    |
| MRK   | 5.6%   |       5621.07 |   137.41 |          40.91 | 13.9%          | 24.4% | 6.3%             | Acción |
| WMT   | 4.9%   |       4942.33 |   123.43 |          40.04 | 13.1%          | 22.7% | 5.3%             | Acción |
| XOM   | 4.7%   |       4664.01 |   161.84 |          28.82 | 16.0%          | 26.6% | 6.6%             | Acción |
| CVX   | 4.1%   |       4133.72 |   213.39 |          19.37 | 15.4%          | 25.4% | 5.8%             | Acción |
| CSCO  | 3.7%   |       3651.89 |   137.15 |          26.63 | 14.4%          | 27.3% | 4.8%             | Acción |
| XLE   | 3.3%   |       3317.75 |    62.63 |          52.97 | 16.0%          | 25.5% | 5.1%             | ETF    |
| IEF   | 3.1%   |       3137.26 |    90.61 |          34.63 | 3.5%           | 8.2%  | 0.3%             | ETF    |
| GLD   | 3.1%   |       3120.37 |   322.98 |           9.66 | 6.6%           | 19.7% | 1.5%             | ETF    |
| COST  | 2.8%   |       2810.7  |  1052.97 |           2.67 | 12.9%          | 22.7% | 3.5%             | Acción |
| AVGO  | 2.7%   |       2668.11 |   393.67 |           6.78 | 16.0%          | 45.7% | 4.3%             | Acción |
| PG    | 2.1%   |       2141.09 |   173.99 |          12.31 | 8.8%           | 18.5% | 1.8%             | Acción |
| BRK-B | 2.0%   |       2031.7  |   591.42 |           3.44 | 10.6%          | 17.3% | 2.2%             | Acción |
| V     | 2.0%   |       2015.1  |   443.12 |           4.55 | 12.1%          | 22.4% | 2.5%             | Acción |
| LIN   | 1.6%   |       1647.8  |   506.7  |           3.25 | 10.8%          | 21.0% | 2.0%             | Acción |
| XLP   | 1.5%   |       1480.78 |    88.25 |          16.78 | 8.5%           | 14.2% | 1.4%             | ETF    |
| AAPL  | 1.3%   |       1263.26 |   339.29 |           3.72 | 13.1%          | 27.8% | 2.0%             | Acción |
| TLT   | 1.2%   |       1194.14 |    79.26 |          15.07 | 1.3%           | 15.6% | 0.2%             | ETF    |
| EEM   | 1.1%   |       1149.38 |    56.46 |          20.36 | 7.6%           | 21.0% | 1.1%             | ETF    |
| MA    | 1.1%   |       1149.34 |   676.85 |           1.7  | 10.9%          | 23.0% | 1.5%             | Acción |
| XLV   | 1.1%   |       1094.18 |   180.74 |           6.05 | 9.0%           | 15.7% | 1.2%             | ETF    |
| XLU   | 1.0%   |        967.37 |    43.02 |          22.49 | 7.2%           | 17.5% | 0.9%             | ETF    |
| JPM   | 1.0%   |        964.32 |   308.78 |           3.12 | 10.0%          | 24.5% | 1.2%             | Acción |
| XLK   | 0.8%   |        821.67 |   165.2  |           4.97 | 10.8%          | 27.2% | 1.2%             | ETF    |
| NVDA  | 0.8%   |        803.1  |   136.38 |           5.89 | 15.4%          | 53.7% | 1.6%             | Acción |
| EFA   | 0.7%   |        749.65 |    99.61 |           7.53 | 7.7%           | 17.0% | 0.8%             | ETF    |
| GOOGL | 0.7%   |        718.11 |   281.93 |           2.55 | 9.2%           | 32.9% | 0.9%             | Acción |
| META  | 0.7%   |        689.83 |   703.99 |           0.98 | 11.4%          | 45.4% | 1.1%             | Acción |
| UNH   | 0.7%   |        674.64 |   350.15 |           1.93 | 5.6%           | 32.6% | 0.6%             | Acción |
| MCD   | 0.7%   |        651.36 |   288.59 |           2.26 | 4.9%           | 18.3% | 0.5%             | Acción |
| DIA   | 0.6%   |        617.13 |   499.25 |           1.24 | 7.8%           | 15.3% | 0.7%             | ETF    |
| MSFT  | 0.6%   |        611.18 |   461.57 |           1.32 | 7.7%           | 28.6% | 0.7%             | Acción |
| SPY   | 0.6%   |        597.3  |   729.94 |           0.82 | 8.6%           | 17.7% | 0.8%             | ETF    |
| AMZN  | 0.5%   |        543.82 |   271.53 |           2    | 10.3%          | 36.7% | 0.8%             | Acción |
| QQQ   | 0.5%   |        535.65 |   669.64 |           0.8  | 9.2%           | 23.8% | 0.7%             | ETF    |
| XLF   | 0.5%   |        498.53 |    55.51 |           8.98 | 7.8%           | 18.4% | 0.6%             | ETF    |
| PEP   | 0.5%   |        488.48 |   139.42 |           3.5  | 4.7%           | 19.5% | 0.4%             | Acción |
| VNQ   | 0.3%   |        330.23 |    96.32 |           3.43 | 6.2%           | 18.9% | 0.4%             | ETF    |

### Comparación de optimizadores y perfiles
|                     | ret_esperado_anual   | vol_anual   |   sharpe_esperado |
|:--------------------|:---------------------|:------------|------------------:|
| min_varianza        | 6.1%                 | 4.9%        |              0.37 |
| max_sharpe          | 10.5%                | 7.7%        |              0.81 |
| risk_parity         | 8.0%                 | 8.4%        |              0.45 |
| hrp                 | 6.9%                 | 6.7%        |              0.39 |
| max_diversificacion | 7.5%                 | 6.4%        |              0.51 |
| equal_weight        | 9.6%                 | 13.0%       |              0.41 |
| perfil_conservador  | 9.1%                 | 7.2%        |              0.67 |
| perfil_moderado     | 11.4%                | 10.4%       |              0.68 |
| perfil_agresivo     | 12.6%                | 12.4%       |              0.67 |

![Pesos](charts/weights.png)

## C. Rendimientos proyectados (Monte Carlo, 50,000 trayectorias)
Escenarios: p5 ≈ pesimista, p50 = base (mediana), p95 ≈ optimista. Son percentiles estadísticos, no límites garantizados.
|                                 | p5    | p25   | p50   | p75   | p95   | prob_perdida   | prob_superar_spy   | var95   | cvar95   |   mediana_usd |
|:--------------------------------|:------|:------|:------|:------|:------|:---------------|:-------------------|:--------|:---------|--------------:|
| ('normal', '1_mes')             | -3.9% | -1.1% | 0.9%  | 3.0%  | 6.0%  | 37.9%          | 53.7%              | 3.9%    | 5.1%     |        100923 |
| ('normal', '3_meses')           | -5.6% | -0.8% | 2.7%  | 6.4%  | 11.9% | 30.2%          | 56.3%              | 5.6%    | 7.6%     |        102733 |
| ('normal', '6_meses')           | -6.4% | 0.5%  | 5.6%  | 10.9% | 19.0% | 22.8%          | 59.0%              | 6.4%    | 9.2%     |        105632 |
| ('normal', '12_meses')          | -5.9% | 3.9%  | 11.5% | 19.6% | 32.2% | 14.6%          | 62.9%              | 5.9%    | 9.8%     |        111509 |
| ('t_student', '1_mes')          | -4.0% | -1.1% | 0.9%  | 2.9%  | 6.0%  | 37.7%          | 53.6%              | 4.0%    | 5.3%     |        100921 |
| ('t_student', '3_meses')        | -5.7% | -0.8% | 2.7%  | 6.3%  | 11.8% | 30.1%          | 56.3%              | 5.7%    | 7.8%     |        102726 |
| ('t_student', '6_meses')        | -6.5% | 0.5%  | 5.5%  | 10.8% | 19.1% | 22.8%          | 59.3%              | 6.5%    | 9.4%     |        105504 |
| ('t_student', '12_meses')       | -5.9% | 4.0%  | 11.5% | 19.6% | 32.2% | 14.6%          | 62.4%              | 5.9%    | 9.9%     |        111457 |
| ('block_bootstrap', '1_mes')    | -3.8% | -0.7% | 1.0%  | 2.7%  | 5.1%  | 34.2%          | 54.0%              | 3.8%    | 5.6%     |        101036 |
| ('block_bootstrap', '3_meses')  | -5.3% | -0.3% | 2.9%  | 6.0%  | 10.4% | 27.1%          | 57.0%              | 5.3%    | 7.6%     |        102888 |
| ('block_bootstrap', '6_meses')  | -5.8% | 1.0%  | 5.6%  | 10.2% | 17.0% | 20.9%          | 59.7%              | 5.8%    | 8.9%     |        105587 |
| ('block_bootstrap', '12_meses') | -5.1% | 4.4%  | 11.2% | 18.3% | 28.9% | 13.3%          | 63.6%              | 5.1%    | 9.2%     |        111225 |

![Monte Carlo](charts/montecarlo.png)

## D. Análisis de riesgo
- VaR/CVaR histórico 1d: 95% 0.95%/1.48% · 99% 1.81%/2.43%
- VaR/CVaR paramétrico (normal) 1d: 95% 1.03%/1.30% · 99% 1.47%/1.69% — subestima colas si hay kurtosis.
- Ulcer Index: 2.83 · Desviación a la baja anual: 7.7% · Tracking error vs SPY: 11.8% · Beta vs SPY: 0.45

### Estrés: pesos actuales reproducidos en crisis históricas
|                | retorno_periodo   | max_drawdown   | peor_dia   |   dias |
|:---------------|:------------------|:---------------|:-----------|-------:|
| COVID_mar_2020 | -26.7%            | -26.9%         | -8.5%      |     24 |
| Bear_2022      | -2.6%             | -12.9%         | -3.2%      |    198 |
| Caida_2018Q4   | -10.7%            | -11.5%         | -2.2%      |     59 |

![Correlaciones](charts/correlations.png)

## E. Simulaciones Monte Carlo — método
Tres métodos: normal multivariada, t-Student multivariada (df≈4.8 estimado por kurtosis) y block bootstrap pareado (bloques de 10 días) recentrado al mismo retorno esperado (portafolio y SPY) que normal y t: solo difiere la forma de la distribución, no la media. La t y el bootstrap capturan colas pesadas que la normal ignora; compara sus p5.

## F. Validación de modelos (walk-forward fuera de muestra)

### combinado_rolling (rebalanceo mensual, costos 10 bps por rotación)
|                     | cagr   | vol   |   sharpe |   sortino | max_drawdown   |   calmar | rotacion_mensual_media   | estabilidad_pesos   |   sharpe_diff_vs_ew |   ic95_lo |   ic95_hi |
|:--------------------|:-------|:------|---------:|----------:|:---------------|---------:|:-------------------------|:--------------------|--------------------:|----------:|----------:|
| min_varianza        | 4.3%   | 4.1%  |     0.48 |      0.68 | -11.5%         |     0.37 | 2.4%                     | 0.98                |               -0.48 |     -1.02 |      0.02 |
| max_sharpe          | 7.0%   | 6.8%  |     0.69 |      0.97 | -11.5%         |     0.61 | 9.8%                     | 0.91                |               -0.27 |     -0.86 |      0.25 |
| risk_parity         | 13.8%  | 13.5% |     0.85 |      1.18 | -32.0%         |     0.43 | 2.9%                     | 0.99                |               -0.11 |     -0.22 |      0.07 |
| hrp                 | 8.1%   | 6.9%  |     0.83 |      1.16 | -15.4%         |     0.53 | 4.3%                     | 0.97                |               -0.13 |     -0.31 |      0.07 |
| max_diversificacion | 7.1%   | 5.4%  |     0.86 |      1.23 | -13.7%         |     0.51 | 3.1%                     | 0.98                |               -0.1  |     -0.55 |      0.33 |
| equal_weight        | 16.5%  | 14.7% |     0.96 |      1.35 | -29.6%         |     0.56 | 2.3%                     | 1.00                |                0    |      0    |      0    |
| perfil_conservador  | 7.8%   | 7.4%  |     0.73 |      1.01 | -14.7%         |     0.53 | 5.4%                     | 0.95                |               -0.23 |     -0.56 |      0.1  |
| perfil_moderado     | 10.5%  | 10.6% |     0.78 |      1.08 | -20.7%         |     0.51 | 7.5%                     | 0.92                |               -0.18 |     -0.46 |      0.07 |
| perfil_agresivo     | 13.9%  | 14.0% |     0.83 |      1.17 | -26.2%         |     0.53 | 8.9%                     | 0.91                |               -0.12 |     -0.35 |      0.07 |
| SPY_buy_hold        | 14.3%  | 17.8% |     0.71 |      1    | -33.7%         |     0.42 | —                        | —                   |               -0.25 |     -0.43 |     -0.11 |
| QQQ_buy_hold        | 18.8%  | 22.5% |     0.77 |      1.1  | -35.1%         |     0.54 | —                        | —                   |               -0.18 |     -0.58 |      0.14 |

### combinado_expanding (rebalanceo mensual, costos 10 bps por rotación)
|                     | cagr   | vol   |   sharpe |   sortino | max_drawdown   |   calmar | rotacion_mensual_media   | estabilidad_pesos   |   sharpe_diff_vs_ew |   ic95_lo |   ic95_hi |
|:--------------------|:-------|:------|---------:|----------:|:---------------|---------:|:-------------------------|:--------------------|--------------------:|----------:|----------:|
| min_varianza        | 4.5%   | 4.2%  |     0.53 |      0.74 | -11.2%         |     0.4  | 1.6%                     | 0.99                |               -0.43 |     -0.96 |      0.05 |
| max_sharpe          | 7.2%   | 6.7%  |     0.74 |      1.05 | -12.1%         |     0.59 | 9.6%                     | 0.91                |               -0.22 |     -0.75 |      0.24 |
| risk_parity         | 15.8%  | 14.1% |     0.94 |      1.33 | -31.7%         |     0.5  | 3.7%                     | 0.98                |               -0.01 |     -0.11 |      0.12 |
| hrp                 | 9.3%   | 7.9%  |     0.88 |      1.23 | -17.0%         |     0.55 | 2.3%                     | 0.99                |               -0.08 |     -0.19 |      0.03 |
| max_diversificacion | 7.0%   | 5.4%  |     0.85 |      1.21 | -14.0%         |     0.5  | 2.1%                     | 0.99                |               -0.11 |     -0.53 |      0.3  |
| equal_weight        | 16.5%  | 14.7% |     0.96 |      1.35 | -29.6%         |     0.56 | 2.3%                     | 1.00                |                0    |      0    |      0    |
| perfil_conservador  | 8.3%   | 7.7%  |     0.77 |      1.07 | -14.9%         |     0.56 | 4.3%                     | 0.96                |               -0.19 |     -0.48 |      0.1  |
| perfil_moderado     | 11.9%  | 11.3% |     0.85 |      1.19 | -22.1%         |     0.54 | 5.9%                     | 0.94                |               -0.11 |     -0.32 |      0.09 |
| perfil_agresivo     | 16.4%  | 15.2% |     0.92 |      1.3  | -28.2%         |     0.58 | 7.1%                     | 0.93                |               -0.04 |     -0.2  |      0.11 |
| SPY_buy_hold        | 14.3%  | 17.8% |     0.71 |      1    | -33.7%         |     0.42 | —                        | —                   |               -0.25 |     -0.43 |     -0.11 |
| QQQ_buy_hold        | 18.8%  | 22.5% |     0.77 |      1.1  | -35.1%         |     0.54 | —                        | —                   |               -0.18 |     -0.58 |      0.14 |

### solo_etfs_rolling (rebalanceo mensual, costos 10 bps por rotación)
|                     | cagr   | vol   |   sharpe |   sortino | max_drawdown   |   calmar | rotacion_mensual_media   | estabilidad_pesos   |   sharpe_diff_vs_ew |   ic95_lo |   ic95_hi |
|:--------------------|:-------|:------|---------:|----------:|:---------------|---------:|:-------------------------|:--------------------|--------------------:|----------:|----------:|
| min_varianza        | 3.3%   | 4.0%  |     0.37 |      0.51 | -11.9%         |     0.27 | 1.8%                     | 0.99                |               -0.29 |     -0.7  |      0.12 |
| max_sharpe          | 5.7%   | 6.4%  |     0.62 |      0.86 | -11.0%         |     0.52 | 8.4%                     | 0.92                |               -0.04 |     -0.49 |      0.4  |
| risk_parity         | 8.2%   | 9.9%  |     0.66 |      0.91 | -24.5%         |     0.33 | 4.7%                     | 0.96                |               -0    |     -0.19 |      0.22 |
| hrp                 | 5.6%   | 6.7%  |     0.58 |      0.8  | -16.2%         |     0.35 | 2.2%                     | 0.99                |               -0.08 |     -0.19 |      0.04 |
| max_diversificacion | 4.2%   | 5.0%  |     0.48 |      0.66 | -14.0%         |     0.3  | 2.7%                     | 0.98                |               -0.18 |     -0.53 |      0.15 |
| equal_weight        | 9.2%   | 11.7% |     0.66 |      0.91 | -26.9%         |     0.34 | 1.6%                     | 1.00                |                0    |      0    |      0    |
| perfil_conservador  | 5.9%   | 6.5%  |     0.63 |      0.86 | -13.9%         |     0.42 | 4.9%                     | 0.95                |               -0.03 |     -0.36 |      0.28 |
| perfil_moderado     | 7.5%   | 9.0%  |     0.65 |      0.89 | -17.9%         |     0.42 | 6.8%                     | 0.93                |               -0.01 |     -0.3  |      0.26 |
| perfil_agresivo     | 9.0%   | 11.6% |     0.65 |      0.89 | -22.4%         |     0.4  | 8.3%                     | 0.92                |               -0.01 |     -0.26 |      0.21 |
| SPY_buy_hold        | 14.1%  | 16.9% |     0.76 |      1.07 | -33.7%         |     0.42 | —                        | —                   |                0.1  |     -0.07 |      0.26 |
| QQQ_buy_hold        | 19.0%  | 21.1% |     0.84 |      1.19 | -35.1%         |     0.54 | —                        | —                   |                0.18 |     -0.14 |      0.47 |

### solo_etfs_expanding (rebalanceo mensual, costos 10 bps por rotación)
|                     | cagr   | vol   |   sharpe |   sortino | max_drawdown   |   calmar | rotacion_mensual_media   | estabilidad_pesos   |   sharpe_diff_vs_ew |   ic95_lo |   ic95_hi |
|:--------------------|:-------|:------|---------:|----------:|:---------------|---------:|:-------------------------|:--------------------|--------------------:|----------:|----------:|
| min_varianza        | 3.5%   | 4.1%  |     0.41 |      0.57 | -11.4%         |     0.3  | 1.2%                     | 1.00                |               -0.25 |     -0.68 |      0.18 |
| max_sharpe          | 5.5%   | 6.5%  |     0.58 |      0.81 | -11.6%         |     0.48 | 8.8%                     | 0.92                |               -0.08 |     -0.57 |      0.37 |
| risk_parity         | 10.4%  | 12.4% |     0.72 |      0.99 | -29.0%         |     0.36 | 1.8%                     | 1.00                |                0.06 |     -0.02 |      0.15 |
| hrp                 | 6.2%   | 7.3%  |     0.62 |      0.85 | -16.7%         |     0.37 | 1.4%                     | 1.00                |               -0.04 |     -0.11 |      0.02 |
| max_diversificacion | 4.2%   | 5.1%  |     0.48 |      0.67 | -14.5%         |     0.29 | 1.6%                     | 0.99                |               -0.18 |     -0.55 |      0.17 |
| equal_weight        | 9.2%   | 11.7% |     0.66 |      0.91 | -26.9%         |     0.34 | 1.6%                     | 1.00                |                0    |      0    |      0    |
| perfil_conservador  | 5.9%   | 6.4%  |     0.63 |      0.87 | -14.3%         |     0.41 | 4.4%                     | 0.96                |               -0.03 |     -0.36 |      0.3  |
| perfil_moderado     | 7.7%   | 8.7%  |     0.69 |      0.95 | -16.4%         |     0.47 | 6.0%                     | 0.94                |                0.03 |     -0.24 |      0.29 |
| perfil_agresivo     | 9.5%   | 11.2% |     0.71 |      0.98 | -22.0%         |     0.43 | 7.5%                     | 0.93                |                0.05 |     -0.15 |      0.24 |
| SPY_buy_hold        | 14.1%  | 16.9% |     0.76 |      1.07 | -33.7%         |     0.42 | —                        | —                   |                0.1  |     -0.07 |      0.26 |
| QQQ_buy_hold        | 19.0%  | 21.1% |     0.84 |      1.19 | -35.1%         |     0.54 | —                        | —                   |                0.18 |     -0.14 |      0.47 |

### solo_acciones_rolling (rebalanceo mensual, costos 10 bps por rotación)
|                     | cagr   | vol   |   sharpe |   sortino | max_drawdown   |   calmar | rotacion_mensual_media   | estabilidad_pesos   |   sharpe_diff_vs_ew |   ic95_lo |   ic95_hi |
|:--------------------|:-------|:------|---------:|----------:|:---------------|---------:|:-------------------------|:--------------------|--------------------:|----------:|----------:|
| min_varianza        | 12.9%  | 14.2% |     0.76 |      1.07 | -31.9%         |     0.4  | 5.3%                     | 0.96                |               -0.31 |     -0.64 |      0.01 |
| max_sharpe          | 14.5%  | 16.5% |     0.76 |      1.07 | -30.4%         |     0.48 | 17.7%                    | 0.83                |               -0.31 |     -0.62 |     -0.06 |
| risk_parity         | 18.5%  | 15.6% |     1.02 |      1.44 | -30.7%         |     0.6  | 2.5%                     | 0.99                |               -0.06 |     -0.13 |      0.03 |
| hrp                 | 16.3%  | 15.1% |     0.92 |      1.3  | -30.7%         |     0.53 | 7.1%                     | 0.94                |               -0.15 |     -0.31 |      0    |
| max_diversificacion | 21.5%  | 15.4% |     1.19 |      1.69 | -29.2%         |     0.74 | 5.5%                     | 0.96                |                0.12 |     -0.09 |      0.31 |
| equal_weight        | 20.7%  | 16.7% |     1.07 |      1.53 | -31.2%         |     0.66 | 2.6%                     | 1.00                |                0    |      0    |      0    |
| perfil_conservador  | 13.8%  | 14.4% |     0.81 |      1.14 | -29.3%         |     0.47 | 5.9%                     | 0.94                |               -0.26 |     -0.52 |     -0.02 |
| perfil_moderado     | 15.2%  | 15.1% |     0.86 |      1.21 | -28.8%         |     0.53 | 7.5%                     | 0.92                |               -0.21 |     -0.43 |     -0.02 |
| perfil_agresivo     | 17.5%  | 16.5% |     0.92 |      1.3  | -29.3%         |     0.6  | 8.7%                     | 0.91                |               -0.15 |     -0.35 |      0.02 |
| SPY_buy_hold        | 14.3%  | 17.8% |     0.71 |      1    | -33.7%         |     0.42 | —                        | —                   |               -0.36 |     -0.57 |     -0.2  |
| QQQ_buy_hold        | 18.8%  | 22.5% |     0.77 |      1.1  | -35.1%         |     0.54 | —                        | —                   |               -0.3  |     -0.69 |      0.03 |

### solo_acciones_expanding (rebalanceo mensual, costos 10 bps por rotación)
|                     | cagr   | vol   |   sharpe |   sortino | max_drawdown   |   calmar | rotacion_mensual_media   | estabilidad_pesos   |   sharpe_diff_vs_ew |   ic95_lo |   ic95_hi |
|:--------------------|:-------|:------|---------:|----------:|:---------------|---------:|:-------------------------|:--------------------|--------------------:|----------:|----------:|
| min_varianza        | 14.9%  | 14.2% |     0.88 |      1.26 | -29.6%         |     0.5  | 2.6%                     | 0.99                |               -0.19 |     -0.54 |      0.15 |
| max_sharpe          | 17.2%  | 17.4% |     0.87 |      1.24 | -28.6%         |     0.6  | 15.3%                    | 0.85                |               -0.2  |     -0.51 |      0.05 |
| risk_parity         | 19.1%  | 15.7% |     1.05 |      1.49 | -30.4%         |     0.63 | 2.5%                     | 1.00                |               -0.02 |     -0.09 |      0.05 |
| hrp                 | 17.8%  | 15.1% |     1.01 |      1.44 | -29.4%         |     0.61 | 5.4%                     | 0.96                |               -0.07 |     -0.2  |      0.07 |
| max_diversificacion | 22.8%  | 15.7% |     1.24 |      1.77 | -28.0%         |     0.82 | 3.4%                     | 0.98                |                0.17 |      0.01 |      0.31 |
| equal_weight        | 20.7%  | 16.7% |     1.07 |      1.53 | -31.2%         |     0.66 | 2.6%                     | 1.00                |                0    |      0    |      0    |
| perfil_conservador  | 15.9%  | 14.6% |     0.93 |      1.31 | -28.4%         |     0.56 | 4.5%                     | 0.96                |               -0.15 |     -0.39 |      0.1  |
| perfil_moderado     | 17.4%  | 15.6% |     0.96 |      1.36 | -29.1%         |     0.6  | 5.9%                     | 0.94                |               -0.11 |     -0.29 |      0.05 |
| perfil_agresivo     | 19.9%  | 17.2% |     1.01 |      1.42 | -30.3%         |     0.66 | 6.8%                     | 0.94                |               -0.07 |     -0.22 |      0.06 |
| SPY_buy_hold        | 14.3%  | 17.8% |     0.71 |      1    | -33.7%         |     0.42 | —                        | —                   |               -0.36 |     -0.57 |     -0.2  |
| QQQ_buy_hold        | 18.8%  | 22.5% |     0.77 |      1.1  | -35.1%         |     0.54 | —                        | —                   |               -0.3  |     -0.69 |      0.03 |

![Walk-forward](charts/backtest.png)

Lectura honesta: compara Sharpe y drawdown contra SPY/QQQ y equal-weight; si un optimizador no supera a lo simple fuera de muestra, su complejidad no se justifica. Columnas IC95: intervalo block bootstrap pareado de Sharpe − Sharpe(1/N); si incluye 0, la diferencia no es distinguible del ruido. Recuerda el sesgo de supervivencia del universo de acciones.

## G. Comparación semanal
Primera corrida v1: aún no hay portafolio anterior. Desde la próxima semana aquí se comparan pesos, retorno real vs esperado y desviación.

## H. Ranking de activos y clasificación
|       | ret_esperado   |   sharpe_hist | vol   | max_dd   | momentum_12_1   |   beta_spy |   corr_portafolio |   score | categoria                |
|:------|:---------------|--------------:|:------|:---------|:----------------|-----------:|------------------:|--------:|:-------------------------|
| COST  | 12.9%          |          0.83 | 20.3% | -31.4%   | 28.7%           |       0.65 |              0.57 |    0.84 | buen_ajustado_por_riesgo |
| KO    | 13.2%          |          0.37 | 17.2% | -37.0%   | 39.4%           |       0.52 |              0.55 |    0.71 | defensivo                |
| JNJ   | 12.1%          |          0.43 | 17.2% | -27.4%   | 33.3%           |       0.49 |              0.49 |    0.7  | defensivo                |
| ABBV  | 14.6%          |          0.64 | 26.2% | -45.1%   | 29.9%           |       0.65 |              0.51 |    0.62 | buen_ajustado_por_riesgo |
| AAPL  | 13.1%          |          0.79 | 28.0% | -43.8%   | 29.8%           |       1.1  |              0.58 |    0.57 | buen_ajustado_por_riesgo |
| MRK   | 13.9%          |          0.35 | 22.0% | -43.4%   | 36.1%           |       0.58 |              0.48 |    0.57 | alto_retorno_esperado    |
| WMT   | 13.1%          |          0.5  | 20.0% | -36.4%   | 16.3%           |       0.48 |              0.49 |    0.51 | defensivo                |
| CVX   | 15.4%          |          0.23 | 26.6% | -55.8%   | 45.5%           |       0.91 |              0.58 |    0.5  | alto_retorno_esperado    |
| V     | 12.1%          |          0.64 | 24.7% | -36.4%   | 21.9%           |       0.98 |              0.59 |    0.48 | buen_ajustado_por_riesgo |
| XOM   | 16.0%          |          0.19 | 25.1% | -62.4%   | 37.5%           |       0.79 |              0.56 |    0.41 | alto_retorno_esperado    |
| LIN   | 10.8%          |          0.43 | 21.1% | -32.6%   | 25.6%           |       0.85 |              0.59 |    0.41 | neutral                  |
| BRK-B | 10.6%          |          0.49 | 19.2% | -29.6%   | 14.6%           |       0.83 |              0.66 |    0.38 | neutral                  |
| XLV   | 9.0%           |          0.52 | 16.2% | -28.4%   | 19.1%           |       0.74 |              0.75 |    0.38 | neutral                  |
| CSCO  | 14.4%          |          0.35 | 26.8% | -49.8%   | 28.5%           |       1.01 |              0.51 |    0.38 | alto_retorno_esperado    |
| XLP   | 8.5%           |          0.43 | 13.9% | -24.5%   | 18.8%           |       0.55 |              0.71 |    0.38 | defensivo                |
| XLK   | 10.8%          |          0.63 | 22.5% | -33.6%   | 11.4%           |       1.2  |              0.55 |    0.34 | buen_ajustado_por_riesgo |
| PG    | 8.8%           |          0.3  | 17.4% | -25.5%   | 23.1%           |       0.48 |              0.49 |    0.29 | defensivo                |
| XLE   | 16.0%          |          0.14 | 27.1% | -71.3%   | 42.2%           |       1.02 |              0.63 |    0.29 | alto_retorno_esperado    |
| AVGO  | 16.0%          |          0.92 | 38.8% | -48.3%   | -6.7%           |       1.41 |              0.37 |    0.28 | diversificador           |
| MA    | 10.9%          |          0.66 | 26.9% | -41.0%   | 15.6%           |       1.1  |              0.6  |    0.25 | buen_ajustado_por_riesgo |

Score documentado en `src/ranking.py`; categorías por reglas explícitas. No es una lista de compra: es insumo del optimizador.

## Apéndice: diagnóstico de covarianza y EDA
|             |   condicion |   eigen_min |   eigen_max |   vol_media_implicita |
|:------------|------------:|------------:|------------:|----------------------:|
| muestral    |    21475    |           0 |        1.07 |                  0.23 |
| ledoit_wolf |     1072.55 |           0 |        1.06 |                  0.24 |
| ewma        |    67808.8  |           0 |        1.21 |                  0.25 |

Jarque-Bera rechaza normalidad en 46/46 activos (p<0.05): las colas pesadas son la norma, de ahí t-Student y bootstrap. Tabla EDA completa en `eda.csv`.

## Limitaciones v1
- Rendimiento esperado = media histórica encogida + tilt momentum; es el insumo más frágil del sistema.
- Sin factores Fama-French, GARCH/DCC ni regímenes HMM (v2).
- Datos Yahoo gratuitos, sin validación cruzada con segunda fuente.
- Sin impuestos ni restricciones de bróker; costos simplificados.
- Sesgo de supervivencia y doble exposición SPY/QQQ ↔ mega-caps.