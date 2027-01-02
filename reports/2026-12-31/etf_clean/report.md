# Informe semanal — Sistema Cuantitativo de Portafolios (universo etf_clean)

**Corte de datos:** 2026-12-31 · **Capital de referencia (ilustrativo):** $100,000 USD · **Tasa libre de riesgo:** ^IRX último valor 4.31% (serie histórica en backtest) · **Semilla:** 20261229

> Contenido educativo y de investigación. No es asesoría financiera personalizada ni una recomendación de compra/venta. Ningún rendimiento está garantizado; los rendimientos esperados son estimaciones de modelo con incertidumbre alta.

> Universo **etf_clean** (v2 fase 1): solo ETFs, sin acciones individuales; no hay sesgo de supervivencia de mega-caps ni doble exposición SPY/QQQ↔acciones, pero la elección de estos 18 ETFs también se hizo con retrospectiva.

## A. Resumen ejecutivo
Perfil moderado: 18 posiciones >1%, retorno esperado del modelo 8.3% anual, volatilidad esperada 8.5%. VaR histórico 95% a 1 día: 0.85%; CVaR 99%: 1.96%.
Monte Carlo (block bootstrap recentrado al mismo mu Y misma vol del modelo que normal/t —Fase 0 v3—, 12 meses): mediana 8.6%, p5 -5.5% (IC95 MC [-5.7%, -5.4%]), p95 23.2%, probabilidad de pérdida 16.3% ±0.32% (IC95 MC), de superar a SPY 50.6%.

## B. Portafolio recomendado por perfil (modelo, no asesoría)
|     | peso   |   capital_usd |   precio |   acciones_est | ret_esperado   | vol   | contrib_riesgo   | tipo   |
|:----|:-------|--------------:|---------:|---------------:|:---------------|:------|:-----------------|:-------|
| SHY | 15.1%  |      15115.7  |    80.92 |         186.8  | 5.3%           | 2.8%  | 1.0%             | ETF    |
| DBC | 14.1%  |      14129.2  |    28.19 |         501.21 | 12.5%          | 19.2% | 19.1%            | ETF    |
| XLE | 10.0%  |       9961.75 |    62.74 |         158.78 | 16.0%          | 25.4% | 21.4%            | ETF    |
| XLV | 9.3%   |       9272.56 |   179.66 |          51.61 | 9.5%           | 15.5% | 9.7%             | ETF    |
| TIP | 6.6%   |       6622.12 |   103.46 |          64.01 | 4.3%           | 6.4%  | 2.1%             | ETF    |
| IEF | 6.1%   |       6139.45 |    89.62 |          68.51 | 3.7%           | 7.9%  | 1.6%             | ETF    |
| HYG | 5.4%   |       5423.52 |    75.58 |          71.76 | 5.5%           | 7.7%  | 3.4%             | ETF    |
| XLU | 4.4%   |       4385.42 |    42.62 |         102.9  | 7.7%           | 17.4% | 5.0%             | ETF    |
| LQD | 4.2%   |       4152.54 |   101.57 |          40.88 | 3.8%           | 8.8%  | 2.0%             | ETF    |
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
| perfil_moderado_regime           | 7.8%                 | 7.6%        |              0.46 |
| perfil_moderado_voltarget        | 8.3%                 | 8.5%        |              0.47 |
| perfil_moderado_regime_voltarget | 7.8%                 | 7.6%        |              0.46 |

![Pesos](charts/weights.png)

## C. Rendimientos proyectados (Monte Carlo, 50,000 trayectorias)
Escenarios: p5 ≈ pesimista, p50 = base (mediana), p95 ≈ optimista. Son percentiles estadísticos, no límites garantizados.
|                                 | p5    | p5_ic95_lo   | p5_ic95_hi   | p25   | p50   | p50_ic95_lo   | p50_ic95_hi   | p75   | p95   | prob_perdida   | prob_perdida_ic95_lo   | prob_perdida_ic95_hi   | prob_superar_spy   | var95   | cvar95   |   mediana_usd | vol_portafolio_anual_objetivo   | base_vol                                                          |
|:--------------------------------|:------|:-------------|:-------------|:------|:------|:--------------|:--------------|:------|:------|:---------------|:-----------------------|:-----------------------|:-------------------|:--------|:---------|--------------:|:--------------------------------|:------------------------------------------------------------------|
| ('normal', '1_mes')             | -3.3% | -3.3%        | -3.2%        | -1.0% | 0.7%  | 0.7%          | 0.7%          | 2.3%  | 4.8%  | 39.3%          | 38.9%                  | 39.7%                  | 50.1%              | 3.3%    | 4.3%     |        100678 | 8.5%                            | modelo (escalada)                                                 |
| ('normal', '3_meses')           | -4.8% | -4.9%        | -4.7%        | -0.9% | 2.0%  | 1.9%          | 2.0%          | 4.9%  | 9.4%  | 32.2%          | 31.8%                  | 32.6%                  | 50.6%              | 4.8%    | 6.5%     |        101988 | 8.5%                            | modelo (escalada)                                                 |
| ('normal', '6_meses')           | -5.7% | -5.8%        | -5.6%        | -0.0% | 4.1%  | 4.0%          | 4.2%          | 8.4%  | 14.8% | 25.1%          | 24.7%                  | 25.5%                  | 50.7%              | 5.7%    | 8.0%     |        104106 | 8.5%                            | modelo (escalada)                                                 |
| ('normal', '12_meses')          | -5.7% | -5.9%        | -5.6%        | 2.3%  | 8.3%  | 8.2%          | 8.4%          | 14.7% | 24.5% | 17.2%          | 16.9%                  | 17.5%                  | 51.1%              | 5.7%    | 8.9%     |        108335 | 8.5%                            | modelo (escalada)                                                 |
| ('t_student', '1_mes')          | -3.3% | -3.4%        | -3.3%        | -1.0% | 0.7%  | 0.6%          | 0.7%          | 2.3%  | 4.8%  | 39.0%          | 38.6%                  | 39.4%                  | 50.1%              | 3.3%    | 4.4%     |        100670 | 8.5%                            | modelo (escalada)                                                 |
| ('t_student', '3_meses')        | -4.9% | -5.0%        | -4.8%        | -0.8% | 2.0%  | 1.9%          | 2.0%          | 4.9%  | 9.3%  | 31.8%          | 31.4%                  | 32.2%                  | 50.4%              | 4.9%    | 6.6%     |        101981 | 8.5%                            | modelo (escalada)                                                 |
| ('t_student', '6_meses')        | -5.8% | -5.9%        | -5.7%        | -0.1% | 4.0%  | 3.9%          | 4.1%          | 8.3%  | 14.8% | 25.3%          | 24.9%                  | 25.7%                  | 50.5%              | 5.8%    | 8.1%     |        104010 | 8.5%                            | modelo (escalada)                                                 |
| ('t_student', '12_meses')       | -5.7% | -5.9%        | -5.6%        | 2.3%  | 8.3%  | 8.2%          | 8.4%          | 14.6% | 24.3% | 17.4%          | 17.1%                  | 17.7%                  | 50.6%              | 5.7%    | 9.0%     |        108336 | 8.5%                            | modelo (escalada)                                                 |
| ('block_bootstrap', '1_mes')    | -3.4% | -3.4%        | -3.3%        | -0.7% | 0.9%  | 0.8%          | 0.9%          | 2.3%  | 4.2%  | 35.0%          | 34.6%                  | 35.4%                  | 49.1%              | 3.4%    | 4.9%     |        100859 | 8.5%                            | modelo (desviaciones escaladas)                                   |
| ('block_bootstrap', '3_meses')  | -4.9% | -5.0%        | -4.8%        | -0.6% | 2.3%  | 2.2%          | 2.3%          | 4.9%  | 8.7%  | 29.3%          | 28.9%                  | 29.7%                  | 49.7%              | 4.9%    | 6.9%     |        102250 | 8.5%                            | modelo (desviaciones escaladas)                                   |
| ('block_bootstrap', '6_meses')  | -5.6% | -5.7%        | -5.5%        | 0.3%  | 4.3%  | 4.2%          | 4.4%          | 8.3%  | 13.9% | 23.5%          | 23.2%                  | 23.9%                  | 50.4%              | 5.6%    | 8.2%     |        104302 | 8.5%                            | modelo (desviaciones escaladas)                                   |
| ('block_bootstrap', '12_meses') | -5.5% | -5.7%        | -5.4%        | 2.7%  | 8.6%  | 8.5%          | 8.7%          | 14.4% | 23.2% | 16.3%          | 16.0%                  | 16.6%                  | 50.6%              | 5.5%    | 9.1%     |        108570 | 8.5%                            | modelo (desviaciones escaladas)                                   |
| ('fhs_garch', '1_mes')          | -3.3% | -3.4%        | -3.3%        | -0.7% | 0.8%  | 0.8%          | 0.9%          | 2.2%  | 4.0%  | 35.2%          | 34.8%                  | 35.6%                  | 46.0%              | 3.3%    | 5.1%     |        100837 | 8.5%                            | modelo incondicional (condicional arranca en sigma_next escalada) |
| ('fhs_garch', '3_meses')        | -5.3% | -5.4%        | -5.2%        | -0.5% | 2.2%  | 2.2%          | 2.2%          | 4.7%  | 8.1%  | 28.6%          | 28.2%                  | 29.0%                  | 45.1%              | 5.3%    | 8.4%     |        102203 | 8.5%                            | modelo incondicional (condicional arranca en sigma_next escalada) |
| ('fhs_garch', '6_meses')        | -6.7% | -6.8%        | -6.5%        | 0.2%  | 4.2%  | 4.2%          | 4.3%          | 7.9%  | 13.1% | 23.8%          | 23.4%                  | 24.2%                  | 44.4%              | 6.7%    | 11.2%    |        104232 | 8.5%                            | modelo incondicional (condicional arranca en sigma_next escalada) |
| ('fhs_garch', '12_meses')       | -7.6% | -7.8%        | -7.3%        | 2.3%  | 8.4%  | 8.3%          | 8.5%          | 14.0% | 22.2% | 17.8%          | 17.5%                  | 18.2%                  | 43.5%              | 7.6%    | 13.6%    |        108369 | 8.5%                            | modelo incondicional (condicional arranca en sigma_next escalada) |
IC95 MC = incertidumbre de simulación con 50,000 trayectorias (binomial para prob. de pérdida, estadístico de orden para p5/mediana), no incertidumbre del modelo. Base de vol por método en `base_vol`: desde Fase 0 v3 los cuatro métodos comparten mu y vol del portafolio (bootstrap escala desviaciones; FHS escala su vol incondicional y arranca en sigma_next condicional escalada).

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
Cuatro métodos: normal multivariada, t-Student multivariada (df≈5.1 estimado por kurtosis), block bootstrap pareado (bloques de 10 días) y FHS (residuos estandarizados GARCH(1,1) remuestreados en bloques con volatilidad dinámica, fase 5), todos recentrados al mismo retorno esperado (portafolio y SPY) y —Fase 0 v3— a la misma volatilidad del portafolio (la del modelo; antes bootstrap/FHS usaban la vol histórica y la comparación entre métodos se confundía con diferencia de vol): solo difiere la forma/dinámica, no la media ni la vol incondicional. La t, el bootstrap y FHS capturan colas y clustering que la normal ignora; compara sus p5 y prob. de pérdida.

## F. Validación de modelos (walk-forward fuera de muestra)

### etf_clean_rolling (rebalanceo mensual, costos 10 bps sobre nocional Σ|Δw|; turnover = UNA VÍA (1/2)Σ|Δw| mensual ×12)
|                     | cagr   | vol   |   sharpe |   sortino | max_drawdown   |   calmar | rotacion_mensual_media   |   estabilidad_pesos |   sharpe_diff_vs_ew |   ic95_lo |   ic95_hi |
|:--------------------|:-------|:------|---------:|----------:|:---------------|---------:|:-------------------------|--------------------:|--------------------:|----------:|----------:|
| min_varianza        | 3.4%   | 3.8%  | 0.415045 |  0.579375 | -11.0%         | 0.306976 | 1.3%                     |            0.984096 |               -0.18 |     -0.53 |      0.19 |
| max_sharpe          | 5.2%   | 5.8%  | 0.594749 |  0.82836  | -10.4%         | 0.502844 | 8.6%                     |            0.915145 |               -0    |     -0.39 |      0.38 |
| risk_parity         | 5.1%   | 5.7%  | 0.587842 |  0.802699 | -12.5%         | 0.409134 | 3.3%                     |            0.961758 |               -0.01 |     -0.29 |      0.23 |
| hrp                 | 4.0%   | 5.1%  | 0.432513 |  0.592169 | -12.1%         | 0.328703 | 0.8%                     |            0.986438 |               -0.16 |     -0.38 |      0.05 |
| max_diversificacion | 4.5%   | 5.1%  | 0.524103 |  0.72614  | -13.7%         | 0.327172 | 1.4%                     |            0.980312 |               -0.07 |     -0.38 |      0.23 |
| equal_weight        | 7.7%   | 10.2% | 0.595158 |  0.818916 | -22.7%         | 0.338132 | 0.5%                     |            0.985933 |                0    |      0    |      0    |
| perfil_conservador  | 5.0%   | 6.1%  | 0.524606 |  0.714544 | -15.1%         | 0.328721 | 2.5%                     |            0.970216 |               -0.07 |     -0.35 |      0.21 |
| perfil_moderado     | 6.3%   | 8.3%  | 0.556729 |  0.759898 | -16.8%         | 0.374781 | 3.9%                     |            0.954547 |               -0.04 |     -0.29 |      0.2  |
| perfil_agresivo     | 7.8%   | 10.7% | 0.586647 |  0.804091 | -21.6%         | 0.36179  | 6.1%                     |            0.933937 |               -0.01 |     -0.22 |      0.18 |
| SPY_buy_hold        | 14.0%  | 16.9% | 0.756182 |  1.06242  | -33.7%         | 0.416396 | —                        |          nan        |                0.16 |     -0.04 |      0.35 |

### etf_clean_expanding (rebalanceo mensual, costos 10 bps sobre nocional Σ|Δw|; turnover = UNA VÍA (1/2)Σ|Δw| mensual ×12)
|                     | cagr   | vol   |   sharpe |   sortino | max_drawdown   |   calmar | rotacion_mensual_media   |   estabilidad_pesos |   sharpe_diff_vs_ew |   ic95_lo |   ic95_hi |
|:--------------------|:-------|:------|---------:|----------:|:---------------|---------:|:-------------------------|--------------------:|--------------------:|----------:|----------:|
| min_varianza        | 3.3%   | 3.9%  | 0.37904  |  0.528859 | -10.8%         | 0.303907 | 0.6%                     |            0.990274 |               -0.22 |     -0.62 |      0.17 |
| max_sharpe          | 5.1%   | 5.7%  | 0.573493 |  0.801586 | -11.2%         | 0.452912 | 8.0%                     |            0.92026  |               -0.02 |     -0.44 |      0.35 |
| risk_parity         | 4.1%   | 5.2%  | 0.445693 |  0.606253 | -13.3%         | 0.3086   | 2.0%                     |            0.974298 |               -0.15 |     -0.44 |      0.11 |
| hrp                 | 4.6%   | 5.4%  | 0.519275 |  0.71568  | -12.3%         | 0.375247 | 0.5%                     |            0.988313 |               -0.08 |     -0.26 |      0.11 |
| max_diversificacion | 4.4%   | 5.2%  | 0.497589 |  0.687873 | -14.3%         | 0.305672 | 0.7%                     |            0.986108 |               -0.1  |     -0.41 |      0.22 |
| equal_weight        | 7.7%   | 10.2% | 0.595158 |  0.818916 | -22.7%         | 0.338132 | 0.5%                     |            0.985933 |                0    |      0    |      0    |
| perfil_conservador  | 5.0%   | 6.1%  | 0.532901 |  0.731024 | -15.5%         | 0.323016 | 1.8%                     |            0.977236 |               -0.06 |     -0.37 |      0.24 |
| perfil_moderado     | 6.5%   | 8.1%  | 0.597524 |  0.823393 | -16.9%         | 0.385295 | 2.8%                     |            0.966098 |                0    |     -0.23 |      0.24 |
| perfil_agresivo     | 7.6%   | 10.3% | 0.585024 |  0.805126 | -22.5%         | 0.337107 | 4.6%                     |            0.948074 |               -0.01 |     -0.17 |      0.15 |
| SPY_buy_hold        | 14.0%  | 16.9% | 0.756182 |  1.06242  | -33.7%         | 0.416396 | —                        |          nan        |                0.16 |     -0.04 |      0.35 |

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

### Deflated Sharpe Ratio honesto (N=199 ensayos del registro de experimentos; legacy N=35 al lado)
| estrategia          |   sharpe_anual |   sr0_anual |   dsr |   dsr_legacy |   sr0_legacy_anual |   psr_vs_0 |   skew |   kurtosis_exceso |   dsr_n35 |   dsr_n300 |
|:--------------------|---------------:|------------:|------:|-------------:|-------------------:|-----------:|-------:|------------------:|----------:|-----------:|
| min_varianza        |           0.42 |        0.54 |  0.32 |         0.78 |                0.2 |       0.94 |  -0.3  |              5.96 |      0.5  |       0.29 |
| max_sharpe          |           0.59 |        0.54 |  0.58 |         0.93 |                0.2 |       0.99 |  -0.52 |              9.01 |      0.74 |       0.54 |
| risk_parity         |           0.59 |        0.54 |  0.57 |         0.92 |                0.2 |       0.98 |  -0.83 |              9.47 |      0.73 |       0.53 |
| hrp                 |           0.43 |        0.54 |  0.35 |         0.8  |                0.2 |       0.94 |  -0.74 |             10.6  |      0.52 |       0.31 |
| max_diversificacion |           0.52 |        0.54 |  0.48 |         0.88 |                0.2 |       0.97 |  -0.36 |              5.47 |      0.65 |       0.44 |
| equal_weight        |           0.6  |        0.54 |  0.58 |         0.92 |                0.2 |       0.99 |  -0.73 |             12.01 |      0.74 |       0.54 |
| perfil_conservador  |           0.52 |        0.54 |  0.48 |         0.88 |                0.2 |       0.97 |  -0.97 |             13.99 |      0.65 |       0.44 |
| perfil_moderado     |           0.56 |        0.54 |  0.52 |         0.9  |                0.2 |       0.98 |  -0.76 |             10.65 |      0.7  |       0.49 |
| perfil_agresivo     |           0.59 |        0.54 |  0.57 |         0.92 |                0.2 |       0.98 |  -0.65 |             10.39 |      0.73 |       0.53 |
| SPY_buy_hold        |           0.76 |        0.54 |  0.79 |         0.98 |                0.2 |       1    |  -0.31 |             14.2  |      0.89 |       0.76 |
Corrección Fase 0 v3: el N=35 anterior era de memoria y omitía sleeves, ventana expanding, PR B CAPM y rejillas completas; V venía de otra población. Ahora N y V salen de `reports/experiment_registry.jsonl` (configuraciones distintas evaluadas OOS; cota inferior: la exploración pre-registro no está). `dsr_legacy` reproduce el número anterior para comparar antes/después. DSR = prob. de que el Sharpe verdadero supere el máximo esperado por azar tras N ensayos (SR0). <0.95 no es concluyente tras selección múltiple; no corrige sesgo de supervivencia. Con el conteo honesto ningún DSR llega a 0.95 en ningún universo: la evidencia ajustada por selección es más débil de lo publicado antes.

### Validación avanzada v3 Fase V (experimental, diagnóstico): PBO/CPCV/purged/nested
PBO/CSCV = 0.895 sobre 9 estrategias, 12870 combinaciones IS/OOS (S=16 bloques): probabilidad de que la mejor estrategia de una mitad quede bajo la mediana en la otra. Sharpe medio de la elegida 0.72 IS -> 0.47 OOS; pendiente de degradación -1.01. PBO alto = la selección entre estrategias no predice fuera de la mitad usada para elegir; es condicional al conjunto y la trayectoria realizados, no una probabilidad calibrada de fracaso futuro.
CPCV: 45 splits, 9 caminos; purged CV: 5 folds con embargo. Miden estabilidad entre particiones; NO sustituyen el walk-forward cronológico causal.

Nested walk-forward de tau (perfil moderado; selección solo con años anteriores al fold externo; oráculo = mejor ex-post por año, inalcanzable):
|                             |   sharpe | cagr   | vol   | max_drawdown   |
|:----------------------------|---------:|:-------|:------|:---------------|
| nested_seleccion_tau        | 0.608504 | 8.0%   | 9.2%  | -17.7%         |
| fijo_tau_0                  | 0.498207 | 6.6%   | 8.6%  | -17.9%         |
| fijo_tau_0.02               | 0.50647  | 6.7%   | 8.6%  | -17.9%         |
| fijo_tau_0.05               | 0.509178 | 6.8%   | 8.7%  | -16.8%         |
| fijo_tau_0.1                | 0.608504 | 8.0%   | 9.2%  | -17.7%         |
| oraculo_expost_inalcanzable | 0.667528 | 8.5%   | 9.1%  | -17.7%         |
Frecuencia de selección inner: tau_0.1 100%. Si nested no supera al tau fijo adoptado, la selección adaptativa no aporta evidencia para cambiar el default.

### Turnover anualizado UNA VÍA ((1/2)Σ|Δw| mensual ×12) y costo breakeven vs 1/N (bps/nocional Σ|Δw|)
|                     |   turnover_anual |   pct_sin_operar |   breakeven_bps_vs_ew |   sharpe_bruto |
|:--------------------|-----------------:|-----------------:|----------------------:|---------------:|
| min_varianza        |             0.16 |             0.9  |             nan       |       0.42342  |
| max_sharpe          |             1.03 |             0.46 |               9.88258 |       0.630705 |
| risk_parity         |             0.4  |             0.89 |               4.43097 |       0.602075 |
| hrp                 |             0.1  |             0.95 |             nan       |       0.436446 |
| max_diversificacion |             0.16 |             0.9  |            -130.236   |       0.530454 |
| perfil_conservador  |             0.3  |             0.83 |             -74.0547  |       0.534239 |
| perfil_moderado     |             0.47 |             0.74 |             -27.6822  |       0.568081 |
| perfil_agresivo     |             0.73 |             0.6  |               3.16861 |       0.600223 |
Turnover una vía: los valores publicados siempre fueron (1/2)Σ|Δw| anual, aunque la ablación v2 los declaraba Σ|Δw| (corrección de etiqueta Fase 0 v3, valores sin cambio; Σ|Δw| anual = 2× turnover). Breakeven negativo = ni a costo cero alcanza a 1/N en Sharpe (requeriría subsidio). Series de pesos OOS por estrategia en `weights_oos/`.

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
| muestral      |     5013.27 |           0 |        0.26 |                  0.16 |
| ledoit_wolf   |      628.08 |           0 |        0.25 |                  0.16 |
| ewma          |    15328.4  |           0 |        0.31 |                  0.16 |
| mp_denoised   |     1868.68 |           0 |        0.25 |                  0.16 |
| ewma_denoised |     3644.99 |           0 |        0.31 |                  0.16 |

Jarque-Bera rechaza normalidad en 18/18 activos (p<0.05): las colas pesadas son la norma, de ahí t-Student y bootstrap. Tabla EDA completa en `eda.csv`.

## Limitaciones (v2)
- Rendimiento esperado = media histórica encogida + tilt momentum (default v1; Black-Litterman ablacionado sin adopción); es el insumo más frágil del sistema.
- Factores = proxies ETF (no Fama-French); GARCH univariado en FHS/híbridos (sin DCC); HMM de régimen con etiquetas frágiles calma/transición y defaults apagados tras ablación.
- Una sola trayectoria histórica OOS; DSR corrige selección múltiple, no sesgo de supervivencia ni régimen futuro.
- Datos Yahoo gratuitos, sin validación cruzada con segunda fuente.
- Sin impuestos ni restricciones de bróker; costos simplificados.
- Sesgo de supervivencia y doble exposición SPY/QQQ ↔ mega-caps en combined; etf_clean lo evita pero sus 18 ETFs también se eligieron con retrospectiva.