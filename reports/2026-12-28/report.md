# Informe semanal — Sistema Cuantitativo de Portafolios (v1)

**Corte de datos:** 2026-12-28 · **Capital de referencia (ilustrativo):** $100,000 USD · **Tasa libre de riesgo:** ^IRX último valor 4.34% · **Semilla:** 20261229

> Contenido educativo y de investigación. No es asesoría financiera personalizada ni una recomendación de compra/venta. Ningún rendimiento está garantizado; los rendimientos esperados son estimaciones de modelo con incertidumbre alta.

> ⚠️ **Sesgo de supervivencia/selección:** las acciones del universo son mega-caps y defensivas conocidas *hoy*, elegidas con retrospectiva. Eso infla los backtests frente a lo que un inversionista habría elegido en el pasado. Interpreta el walk-forward como cota optimista, no como promesa. Además SPY/QQQ ya contienen a esas mega-caps: hay doble exposición, visible en las contribuciones al riesgo.

## A. Resumen ejecutivo
Perfil moderado: 25 posiciones >1%, retorno esperado del modelo 11.5% anual, volatilidad esperada 10.3%. VaR histórico 95% a 1 día: 0.96%; CVaR 99%: 2.42%.
Monte Carlo (block bootstrap, 12 meses): mediana 16.1%, p5 -1.0%, p95 34.6%, probabilidad de pérdida 6.2%, de superar a SPY 67.0%.

## B. Portafolio recomendado por perfil (modelo, no asesoría)
|       | peso   |   capital_usd |   precio |   acciones_est | ret_esperado   | vol   | contrib_riesgo   | tipo   |
|:------|:-------|--------------:|---------:|---------------:|:---------------|:------|:-----------------|:-------|
| KO    | 8.8%   |       8790.92 |    94.86 |          92.67 | 13.5%          | 16.8% | 7.9%             | Acción |
| DBC   | 7.3%   |       7310.4  |    28.07 |         260.43 | 11.2%          | 19.3% | 5.1%             | ETF    |
| JNJ   | 6.6%   |       6565.9  |   259.13 |          25.34 | 12.3%          | 18.3% | 5.7%             | Acción |
| ABBV  | 6.5%   |       6491.35 |   293.21 |          22.14 | 14.9%          | 23.4% | 7.6%             | Acción |
| SHY   | 6.4%   |       6368.32 |    81.12 |          78.5  | 5.1%           | 3.7%  | 0.2%             | ETF    |
| WMT   | 5.4%   |       5367.35 |   124.33 |          43.17 | 13.6%          | 22.7% | 5.8%             | Acción |
| MRK   | 5.3%   |       5278.63 |   138.22 |          38.19 | 13.8%          | 24.4% | 5.9%             | Acción |
| XOM   | 4.6%   |       4557.02 |   161.4  |          28.23 | 16.0%          | 26.6% | 6.5%             | Acción |
| CVX   | 4.2%   |       4172.98 |   213.21 |          19.57 | 15.5%          | 25.4% | 5.8%             | Acción |
| IEF   | 3.3%   |       3266.75 |    90.72 |          36.01 | 3.8%           | 8.2%  | 0.3%             | ETF    |
| XLE   | 3.3%   |       3258.38 |    62.3  |          52.3  | 16.0%          | 25.5% | 5.0%             | ETF    |
| CSCO  | 3.0%   |       3001.04 |   132.2  |          22.7  | 13.7%          | 27.3% | 3.9%             | Acción |
| GLD   | 3.0%   |       2991.67 |   329.02 |           9.09 | 6.5%           | 19.7% | 1.4%             | ETF    |
| AVGO  | 2.7%   |       2727.52 |   404.12 |           6.75 | 16.0%          | 45.7% | 4.4%             | Acción |
| COST  | 2.7%   |       2702.71 |  1053.08 |           2.57 | 12.9%          | 22.7% | 3.4%             | Acción |
| PG    | 2.1%   |       2128.42 |   175.35 |          12.14 | 9.0%           | 18.5% | 1.9%             | Acción |
| BRK-B | 2.1%   |       2081.4  |   589.19 |           3.53 | 10.8%          | 17.3% | 2.3%             | Acción |
| V     | 2.0%   |       1983.52 |   447.08 |           4.44 | 12.2%          | 22.4% | 2.5%             | Acción |
| LIN   | 1.6%   |       1583.37 |   510.27 |           3.1  | 10.8%          | 21.0% | 1.9%             | Acción |
| XLP   | 1.6%   |       1574.48 |    89.29 |          17.63 | 8.9%           | 14.2% | 1.5%             | ETF    |
| AAPL  | 1.3%   |       1332.69 |   343.76 |           3.88 | 13.4%          | 27.9% | 2.1%             | Acción |
| TLT   | 1.2%   |       1244.33 |    79.67 |          15.62 | 1.6%           | 15.6% | 0.2%             | ETF    |
| MA    | 1.1%   |       1126.88 |   682.01 |           1.65 | 11.0%          | 23.2% | 1.5%             | Acción |
| XLV   | 1.1%   |       1100.23 |   181.35 |           6.07 | 9.1%           | 15.7% | 1.2%             | ETF    |
| XLU   | 1.0%   |       1024.39 |    43.63 |          23.48 | 7.5%           | 17.5% | 1.0%             | ETF    |
| EEM   | 1.0%   |        978.01 |    56.77 |          17.23 | 7.2%           | 21.0% | 0.9%             | ETF    |
| NVDA  | 1.0%   |        965.52 |   141.85 |           6.81 | 16.0%          | 53.7% | 1.9%             | Acción |
| JPM   | 0.9%   |        900.98 |   311.42 |           2.89 | 9.9%           | 24.5% | 1.1%             | Acción |
| XLK   | 0.8%   |        766.47 |   167.34 |           4.58 | 10.6%          | 27.2% | 1.1%             | ETF    |
| EFA   | 0.8%   |        757.9  |   100.21 |           7.56 | 7.8%           | 17.0% | 0.8%             | ETF    |
| MCD   | 0.7%   |        684.77 |   287.81 |           2.38 | 5.2%           | 18.3% | 0.6%             | Acción |
| META  | 0.7%   |        671.18 |   729.11 |           0.92 | 11.2%          | 45.4% | 1.0%             | Acción |
| MSFT  | 0.7%   |        663.78 |   463.73 |           1.43 | 8.1%           | 28.6% | 0.8%             | Acción |
| UNH   | 0.6%   |        645.89 |   355.21 |           1.82 | 5.6%           | 32.6% | 0.6%             | Acción |
| GOOGL | 0.6%   |        644.08 |   290.16 |           2.22 | 8.8%           | 32.9% | 0.8%             | Acción |
| DIA   | 0.6%   |        611.14 |   504.08 |           1.21 | 7.8%           | 15.3% | 0.7%             | ETF    |
| SPY   | 0.6%   |        578.83 |   738.58 |           0.78 | 8.6%           | 17.7% | 0.7%             | ETF    |
| PEP   | 0.5%   |        542.49 |   141.34 |           3.84 | 5.2%           | 19.5% | 0.5%             | Acción |
| QQQ   | 0.5%   |        501.06 |   678.67 |           0.74 | 9.0%           | 23.8% | 0.7%             | ETF    |
| XLF   | 0.5%   |        497.83 |    55.98 |           8.89 | 7.9%           | 18.4% | 0.6%             | ETF    |
| AMZN  | 0.5%   |        461.21 |   274.04 |           1.68 | 9.8%           | 36.7% | 0.7%             | Acción |
| VNQ   | 0.4%   |        361.32 |    98.08 |           3.68 | 6.6%           | 18.9% | 0.4%             | ETF    |

### Comparación de optimizadores y perfiles
|                     | ret_esperado_anual   | vol_anual   |   sharpe_esperado |
|:--------------------|:---------------------|:------------|------------------:|
| min_varianza        | 6.3%                 | 4.9%        |              0.41 |
| max_sharpe          | 10.6%                | 7.5%        |              0.83 |
| risk_parity         | 9.5%                 | 11.1%       |              0.47 |
| hrp                 | 7.1%                 | 6.7%        |              0.41 |
| max_diversificacion | 7.7%                 | 6.4%        |              0.53 |
| equal_weight        | 9.7%                 | 13.0%       |              0.41 |
| perfil_conservador  | 9.3%                 | 7.2%        |              0.69 |
| perfil_moderado     | 11.5%                | 10.3%       |              0.69 |
| perfil_agresivo     | 12.7%                | 12.3%       |              0.68 |

![Pesos](charts/weights.png)

## C. Rendimientos proyectados (Monte Carlo, 50,000 trayectorias)
Escenarios: p5 ≈ pesimista, p50 = base (mediana), p95 ≈ optimista. Son percentiles estadísticos, no límites garantizados.
|                                 | p5    | p25   | p50   | p75   | p95   | prob_perdida   | prob_superar_spy   | var95   | cvar95   |   mediana_usd |
|:--------------------------------|:------|:------|:------|:------|:------|:---------------|:-------------------|:--------|:---------|--------------:|
| ('normal', '1_mes')             | -3.9% | -1.1% | 0.9%  | 3.0%  | 6.0%  | 37.8%          | 50.0%              | 3.9%    | 5.1%     |        100930 |
| ('normal', '3_meses')           | -5.5% | -0.8% | 2.8%  | 6.4%  | 11.9% | 29.9%          | 50.3%              | 5.5%    | 7.5%     |        102760 |
| ('normal', '6_meses')           | -6.3% | 0.6%  | 5.7%  | 11.0% | 19.0% | 22.5%          | 50.3%              | 6.3%    | 9.1%     |        105678 |
| ('normal', '12_meses')          | -5.8% | 4.1%  | 11.6% | 19.6% | 32.2% | 14.3%          | 50.8%              | 5.8%    | 9.6%     |        111627 |
| ('t_student', '1_mes')          | -3.9% | -1.1% | 0.9%  | 2.9%  | 5.9%  | 37.7%          | 49.8%              | 3.9%    | 5.3%     |        100921 |
| ('t_student', '3_meses')        | -5.6% | -0.7% | 2.8%  | 6.3%  | 11.8% | 29.6%          | 50.1%              | 5.6%    | 7.7%     |        102777 |
| ('t_student', '6_meses')        | -6.4% | 0.6%  | 5.6%  | 10.9% | 19.1% | 22.7%          | 50.2%              | 6.4%    | 9.3%     |        105580 |
| ('t_student', '12_meses')       | -5.8% | 4.1%  | 11.6% | 19.7% | 32.1% | 14.4%          | 50.2%              | 5.8%    | 9.9%     |        111571 |
| ('block_bootstrap', '1_mes')    | -3.4% | -0.4% | 1.4%  | 3.0%  | 5.5%  | 29.3%          | 54.9%              | 3.4%    | 5.2%     |        101392 |
| ('block_bootstrap', '3_meses')  | -4.3% | 0.7%  | 3.9%  | 7.0%  | 11.6% | 20.5%          | 58.8%              | 4.3%    | 6.6%     |        103945 |
| ('block_bootstrap', '6_meses')  | -3.7% | 3.1%  | 7.8%  | 12.5% | 19.5% | 13.2%          | 62.4%              | 3.7%    | 6.8%     |        107847 |
| ('block_bootstrap', '12_meses') | -1.0% | 8.9%  | 16.1% | 23.4% | 34.6% | 6.2%           | 67.0%              | 1.0%    | 5.1%     |        116087 |

![Monte Carlo](charts/montecarlo.png)

## D. Análisis de riesgo
- VaR/CVaR histórico 1d: 95% 0.96%/1.47% · 99% 1.77%/2.42%
- VaR/CVaR paramétrico (normal) 1d: 95% 1.02%/1.30% · 99% 1.47%/1.69% — subestima colas si hay kurtosis.
- Ulcer Index: 2.84 · Desviación a la baja anual: 7.7% · Tracking error vs SPY: 11.8% · Beta vs SPY: 0.45

### Estrés: pesos actuales reproducidos en crisis históricas
|                | retorno_periodo   | max_drawdown   | peor_dia   |   dias |
|:---------------|:------------------|:---------------|:-----------|-------:|
| COVID_mar_2020 | -26.6%            | -26.8%         | -8.5%      |     24 |
| Bear_2022      | -2.5%             | -12.9%         | -3.2%      |    198 |
| Caida_2018Q4   | -10.6%            | -11.4%         | -2.2%      |     59 |

![Correlaciones](charts/correlations.png)

## E. Simulaciones Monte Carlo — método
Tres métodos: normal multivariada, t-Student multivariada (df≈4.8 estimado por kurtosis) y block bootstrap pareado (bloques de 10 días). La t y el bootstrap capturan colas pesadas que la normal ignora; compara sus p5.

## F. Validación de modelos (walk-forward fuera de muestra)

### combinado_rolling (rebalanceo mensual, costos 10 bps por rotación)
|                     | cagr   | vol   |   sharpe |   sortino | max_drawdown   |   calmar | rotacion_mensual_media   | estabilidad_pesos   |
|:--------------------|:-------|:------|---------:|----------:|:---------------|---------:|:-------------------------|:--------------------|
| min_varianza        | 4.4%   | 4.2%  |     0.03 |      0.04 | -11.4%         |     0.39 | 2.0%                     | 0.98                |
| max_sharpe          | 9.1%   | 9.3%  |     0.51 |      0.63 | -14.3%         |     0.64 | 18.0%                    | 0.82                |
| risk_parity         | 11.8%  | 11.8% |     0.63 |      0.72 | -28.5%         |     0.41 | 4.1%                     | 0.96                |
| hrp                 | 8.4%   | 7.1%  |     0.58 |      0.68 | -15.6%         |     0.54 | 3.7%                     | 0.97                |
| max_diversificacion | 7.3%   | 5.5%  |     0.55 |      0.74 | -13.5%         |     0.54 | 2.5%                     | 0.98                |
| equal_weight        | 17.0%  | 14.8% |     0.85 |      1.01 | -29.7%         |     0.57 | 0.4%                     | 1.00                |
| SPY_buy_hold        | 14.4%  | 17.8% |     0.57 |      0.69 | -33.7%         |     0.43 | —                        | —                   |
| QQQ_buy_hold        | 19.0%  | 22.5% |     0.65 |      0.83 | -35.1%         |     0.54 | —                        | —                   |

### combinado_expanding (rebalanceo mensual, costos 10 bps por rotación)
|                     | cagr   | vol   |   sharpe |   sortino | max_drawdown   |   calmar | rotacion_mensual_media   | estabilidad_pesos   |
|:--------------------|:-------|:------|---------:|----------:|:---------------|---------:|:-------------------------|:--------------------|
| min_varianza        | 4.7%   | 4.2%  |     0.08 |      0.11 | -11.0%         |     0.42 | 1.0%                     | 0.99                |
| max_sharpe          | 9.1%   | 9.4%  |     0.5  |      0.61 | -18.9%         |     0.48 | 15.8%                    | 0.85                |
| risk_parity         | 14.0%  | 12.4% |     0.78 |      0.89 | -28.0%         |     0.5  | 1.3%                     | 0.99                |
| hrp                 | 9.7%   | 8.1%  |     0.66 |      0.78 | -17.2%         |     0.56 | 1.3%                     | 0.99                |
| max_diversificacion | 7.3%   | 5.5%  |     0.54 |      0.73 | -13.8%         |     0.53 | 1.1%                     | 0.99                |
| equal_weight        | 17.0%  | 14.8% |     0.85 |      1.01 | -29.7%         |     0.57 | 0.4%                     | 1.00                |
| SPY_buy_hold        | 14.4%  | 17.8% |     0.57 |      0.69 | -33.7%         |     0.43 | —                        | —                   |
| QQQ_buy_hold        | 19.0%  | 22.5% |     0.65 |      0.83 | -35.1%         |     0.54 | —                        | —                   |

### solo_etfs_rolling (rebalanceo mensual, costos 10 bps por rotación)
|                     | cagr   | vol   |   sharpe |   sortino | max_drawdown   |   calmar | rotacion_mensual_media   | estabilidad_pesos   |
|:--------------------|:-------|:------|---------:|----------:|:---------------|---------:|:-------------------------|:--------------------|
| min_varianza        | 3.4%   | 4.1%  |    -0.24 |     -0.31 | -11.7%         |     0.29 | 1.3%                     | 0.99                |
| max_sharpe          | 7.8%   | 8.7%  |     0.4  |      0.49 | -13.2%         |     0.59 | 16.2%                    | 0.84                |
| risk_parity         | 6.0%   | 8.6%  |     0.19 |      0.23 | -22.4%         |     0.27 | 2.0%                     | 0.98                |
| hrp                 | 5.9%   | 6.8%  |     0.22 |      0.27 | -16.6%         |     0.35 | 1.4%                     | 0.99                |
| max_diversificacion | 4.4%   | 5.1%  |     0.01 |      0.01 | -13.7%         |     0.32 | 2.2%                     | 0.98                |
| equal_weight        | 9.5%   | 11.8% |     0.44 |      0.53 | -27.2%         |     0.35 | 0.3%                     | 1.00                |
| SPY_buy_hold        | 14.2%  | 16.9% |     0.59 |      0.72 | -33.7%         |     0.42 | —                        | —                   |
| QQQ_buy_hold        | 19.1%  | 21.1% |     0.7  |      0.89 | -35.1%         |     0.54 | —                        | —                   |

### solo_etfs_expanding (rebalanceo mensual, costos 10 bps por rotación)
|                     | cagr   | vol   |   sharpe |   sortino | max_drawdown   |   calmar | rotacion_mensual_media   | estabilidad_pesos   |
|:--------------------|:-------|:------|---------:|----------:|:---------------|---------:|:-------------------------|:--------------------|
| min_varianza        | 3.6%   | 4.1%  |    -0.18 |     -0.25 | -11.2%         |     0.32 | 0.6%                     | 1.00                |
| max_sharpe          | 7.8%   | 8.6%  |     0.4  |      0.48 | -14.6%         |     0.53 | 17.4%                    | 0.83                |
| risk_parity         | 6.3%   | 7.2%  |     0.27 |      0.34 | -17.2%         |     0.37 | 1.7%                     | 0.99                |
| hrp                 | 6.5%   | 7.4%  |     0.29 |      0.35 | -17.2%         |     0.38 | 0.4%                     | 1.00                |
| max_diversificacion | 4.4%   | 5.1%  |     0.02 |      0.02 | -14.2%         |     0.31 | 0.9%                     | 0.99                |
| equal_weight        | 9.5%   | 11.8% |     0.44 |      0.53 | -27.2%         |     0.35 | 0.3%                     | 1.00                |
| SPY_buy_hold        | 14.2%  | 16.9% |     0.59 |      0.72 | -33.7%         |     0.42 | —                        | —                   |
| QQQ_buy_hold        | 19.1%  | 21.1% |     0.7  |      0.89 | -35.1%         |     0.54 | —                        | —                   |

### solo_acciones_rolling (rebalanceo mensual, costos 10 bps por rotación)
|                     | cagr   | vol   |   sharpe |   sortino | max_drawdown   |   calmar | rotacion_mensual_media   | estabilidad_pesos   |
|:--------------------|:-------|:------|---------:|----------:|:---------------|---------:|:-------------------------|:--------------------|
| min_varianza        | 13.2%  | 14.3% |     0.62 |      0.75 | -31.9%         |     0.42 | 4.9%                     | 0.96                |
| max_sharpe          | 16.5%  | 17.3% |     0.7  |      0.87 | -30.1%         |     0.55 | 18.5%                    | 0.82                |
| risk_parity         | 18.8%  | 15.8% |     0.92 |      1.1  | -30.6%         |     0.62 | 1.0%                     | 0.99                |
| hrp                 | 16.7%  | 15.2% |     0.81 |      0.97 | -30.7%         |     0.54 | 6.6%                     | 0.94                |
| max_diversificacion | 22.0%  | 15.6% |     1.13 |      1.36 | -29.3%         |     0.75 | 4.6%                     | 0.96                |
| equal_weight        | 21.1%  | 16.8% |     1    |      1.19 | -31.3%         |     0.67 | 0.4%                     | 1.00                |
| SPY_buy_hold        | 14.4%  | 17.8% |     0.57 |      0.69 | -33.7%         |     0.43 | —                        | —                   |
| QQQ_buy_hold        | 19.0%  | 22.5% |     0.65 |      0.83 | -35.1%         |     0.54 | —                        | —                   |

### solo_acciones_expanding (rebalanceo mensual, costos 10 bps por rotación)
|                     | cagr   | vol   |   sharpe |   sortino | max_drawdown   |   calmar | rotacion_mensual_media   | estabilidad_pesos   |
|:--------------------|:-------|:------|---------:|----------:|:---------------|---------:|:-------------------------|:--------------------|
| min_varianza        | 15.2%  | 14.3% |     0.76 |      0.95 | -29.7%         |     0.51 | 1.8%                     | 0.99                |
| max_sharpe          | 18.9%  | 18.3% |     0.8  |      1    | -28.4%         |     0.67 | 15.3%                    | 0.85                |
| risk_parity         | 19.5%  | 15.8% |     0.96 |      1.15 | -30.6%         |     0.64 | 0.5%                     | 1.00                |
| hrp                 | 18.2%  | 15.2% |     0.91 |      1.1  | -29.4%         |     0.62 | 4.4%                     | 0.96                |
| max_diversificacion | 23.4%  | 15.8% |     1.2  |      1.45 | -28.2%         |     0.83 | 1.9%                     | 0.98                |
| equal_weight        | 21.1%  | 16.8% |     1    |      1.19 | -31.3%         |     0.67 | 0.4%                     | 1.00                |
| SPY_buy_hold        | 14.4%  | 17.8% |     0.57 |      0.69 | -33.7%         |     0.43 | —                        | —                   |
| QQQ_buy_hold        | 19.0%  | 22.5% |     0.65 |      0.83 | -35.1%         |     0.54 | —                        | —                   |

![Walk-forward](charts/backtest.png)

Lectura honesta: compara Sharpe y drawdown contra SPY/QQQ y equal-weight; si un optimizador no supera a lo simple fuera de muestra, su complejidad no se justifica. Recuerda el sesgo de supervivencia del universo de acciones.

## G. Comparación semanal
Primera corrida v1: aún no hay portafolio anterior. Desde la próxima semana aquí se comparan pesos, retorno real vs esperado y desviación.

## H. Ranking de activos y clasificación
|       | ret_esperado   |   sharpe_hist | vol   | max_dd   | momentum_12_1   |   beta_spy |   corr_portafolio |   score | categoria                |
|:------|:---------------|--------------:|:------|:---------|:----------------|-----------:|------------------:|--------:|:-------------------------|
| COST  | 12.9%          |          0.83 | 20.3% | -31.4%   | 28.9%           |       0.65 |              0.57 |    0.84 | buen_ajustado_por_riesgo |
| KO    | 13.5%          |          0.37 | 17.2% | -37.0%   | 41.9%           |       0.52 |              0.56 |    0.75 | defensivo                |
| JNJ   | 12.3%          |          0.43 | 17.2% | -27.4%   | 34.6%           |       0.49 |              0.49 |    0.72 | defensivo                |
| ABBV  | 14.9%          |          0.64 | 26.2% | -45.1%   | 31.9%           |       0.65 |              0.52 |    0.66 | buen_ajustado_por_riesgo |
| AAPL  | 13.4%          |          0.79 | 28.0% | -43.8%   | 30.3%           |       1.1  |              0.58 |    0.59 | buen_ajustado_por_riesgo |
| WMT   | 13.6%          |          0.5  | 20.0% | -36.4%   | 19.0%           |       0.48 |              0.5  |    0.58 | defensivo                |
| MRK   | 13.8%          |          0.35 | 22.0% | -43.4%   | 34.5%           |       0.58 |              0.47 |    0.54 | alto_retorno_esperado    |
| CVX   | 15.5%          |          0.23 | 26.6% | -55.8%   | 45.3%           |       0.91 |              0.57 |    0.5  | alto_retorno_esperado    |
| V     | 12.2%          |          0.65 | 24.7% | -36.4%   | 20.4%           |       0.98 |              0.59 |    0.47 | buen_ajustado_por_riesgo |
| XLP   | 8.9%           |          0.43 | 13.9% | -24.5%   | 20.4%           |       0.55 |              0.72 |    0.43 | defensivo                |
| BRK-B | 10.8%          |          0.49 | 19.2% | -29.6%   | 15.6%           |       0.83 |              0.66 |    0.41 | neutral                  |
| LIN   | 10.8%          |          0.44 | 21.1% | -32.6%   | 24.7%           |       0.85 |              0.59 |    0.4  | neutral                  |
| XLV   | 9.1%           |          0.52 | 16.2% | -28.4%   | 19.4%           |       0.74 |              0.75 |    0.39 | neutral                  |
| XOM   | 16.0%          |          0.19 | 25.1% | -62.4%   | 36.1%           |       0.79 |              0.56 |    0.39 | alto_retorno_esperado    |
| PG    | 9.0%           |          0.3  | 17.4% | -25.5%   | 23.4%           |       0.48 |              0.49 |    0.31 | defensivo                |
| XLK   | 10.6%          |          0.63 | 22.5% | -33.6%   | 6.9%            |       1.2  |              0.54 |    0.29 | buen_ajustado_por_riesgo |
| XLE   | 16.0%          |          0.13 | 27.1% | -71.3%   | 40.0%           |       1.02 |              0.63 |    0.27 | alto_retorno_esperado    |
| CSCO  | 13.7%          |          0.34 | 26.8% | -49.8%   | 23.0%           |       1.01 |              0.49 |    0.27 | alto_retorno_esperado    |
| MA    | 11.0%          |          0.66 | 26.9% | -41.0%   | 14.6%           |       1.1  |              0.6  |    0.25 | buen_ajustado_por_riesgo |
| AVGO  | 16.0%          |          0.92 | 38.8% | -48.3%   | -13.6%          |       1.41 |              0.36 |    0.24 | diversificador           |

Score documentado en `src/ranking.py`; categorías por reglas explícitas. No es una lista de compra: es insumo del optimizador.

## Apéndice: diagnóstico de covarianza y EDA
|             |   condicion |   eigen_min |   eigen_max |   vol_media_implicita |
|:------------|------------:|------------:|------------:|----------------------:|
| muestral    |    21471    |           0 |        1.08 |                  0.23 |
| ledoit_wolf |     1076.23 |           0 |        1.06 |                  0.24 |
| ewma        |    70938.4  |           0 |        1.23 |                  0.25 |

Jarque-Bera rechaza normalidad en 46/46 activos (p<0.05): las colas pesadas son la norma, de ahí t-Student y bootstrap. Tabla EDA completa en `eda.csv`.

## Limitaciones v1
- Rendimiento esperado = media histórica encogida + tilt momentum; es el insumo más frágil del sistema.
- Sin factores Fama-French, GARCH/DCC ni regímenes HMM (v2).
- Datos Yahoo gratuitos, sin validación cruzada con segunda fuente.
- Sin impuestos ni restricciones de bróker; costos simplificados.
- Sesgo de supervivencia y doble exposición SPY/QQQ ↔ mega-caps.