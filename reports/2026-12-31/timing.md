# Adenda regimenes y riesgo dinamico — score legado de contexto (corte 2026-12-31)

> Investigación educativa, no asesoría financiera personalizada. Score con
> pesos-prior documentados en `config.yaml`, no optimizados en muestra.
> Señales sin look-ahead; HMM reentrenado trimestralmente (expanding) con
> probabilidades filtradas. Series omitidas: ninguna.

## Lectura actual
- **Score legado de contexto SPY: 48.3/100** (no es senal de compra demostrada) (percentil histórico 29 desde 2015-07-31).
- Componentes: tendencia 56, contrarian 45,
  régimen 30, estrés macro/geo 59,
  estacionalidad 58.
- Régimen HMM: calma 0.0%, transición 0.1%,
  estrés 99.9%. Estados (μ anual / vol anual):
  27%/10%, 29%/12%, 1%/18%.

## Validación walk-forward (2015-07-31 → 2026-12-31, costos 10 bps)
| regla           |     cagr |      vol |   sharpe |    maxdd |   retorno_total |   rotacion_mensual |   pct_invertido |   aportado |   valor_final |
|:----------------|---------:|---------:|---------:|---------:|----------------:|-------------------:|----------------:|-----------:|--------------:|
| buy_hold        |   0.1329 |   0.1788 |   0.6637 |  -0.3372 |          3.1457 |             0      |          1      |        nan |           nan |
| escala_score    |   0.109  |   0.1357 |   0.6671 |  -0.2619 |          2.2509 |             0.0238 |          0.7804 |        nan |           nan |
| binaria_score   |   0.0976 |   0.1263 |   0.6251 |  -0.2331 |          1.8897 |             0.0985 |          0.7926 |        nan |           nan |
| tendencia_200ma |   0.0735 |   0.1272 |   0.4471 |  -0.2453 |          1.2445 |             0.1752 |          0.8178 |        nan |           nan |
| dca_fijo        | nan      | nan      | nan      | nan      |          1.6828 |           nan      |        nan      |     137000 |        367539 |
| dca_score       | nan      | nan      | nan      | nan      |          1.6707 |           nan      |        nan      |     145313 |        388093 |

**Veredicto honesto:** el timing NO aporta alfa fuera de muestra: a lo sumo recorta volatilidad/drawdown a costa de CAGR, con IC ~0 o negativo y quintiles no monótonos (Q1 rinde parecido a Q5 a 6m) (Sharpe escala 0.67 vs buy&hold
0.66; CAGR 10.9% vs 13.3%; maxDD
-26.2% vs -33.7%; exposición media 78%).
IC de Spearman score→forward: 1m -0.05, 3m -0.09, 6m -0.07
(etiquetas solapadas en 3/6m: significancia inflada, ver limitantes).

## Quintiles de score → retorno forward SPY
| score   |   ('fwd_1m', 'mean') |   ('fwd_1m', 'count') |   ('fwd_3m', 'mean') |   ('fwd_3m', 'count') |   ('fwd_6m', 'mean') |   ('fwd_6m', 'count') |
|:--------|---------------------:|----------------------:|---------------------:|----------------------:|---------------------:|----------------------:|
| Q1 bajo |               0.0197 |                    28 |               0.0506 |                    28 |               0.0874 |                    28 |
| Q2      |               0.0151 |                    26 |               0.027  |                    25 |               0.075  |                    25 |
| Q3      |               0.0024 |                    28 |               0.0268 |                    28 |               0.0797 |                    25 |
| Q4      |               0.0092 |                    27 |               0.0358 |                    27 |               0.0524 |                    26 |
| Q5 alto |               0.0187 |                    28 |               0.026  |                    28 |               0.0731 |                    28 |

## Régimen dominante → retorno forward 3m (descriptivo)
|              |   mean |   median |   count |
|:-------------|-------:|---------:|--------:|
| p_calma      | 0.0331 |   0.0404 |      56 |
| p_estres     | 0.0388 |   0.055  |      65 |
| p_transicion | 0.0109 |   0.0175 |      15 |

## Estacionalidad mensual (descriptiva, n≈17 por mes)
|   mes |   n |   media |   mediana |   pct_positivo |   t_stat |   media_encogida |
|------:|----:|--------:|----------:|---------------:|---------:|-----------------:|
|     1 |  16 |  0.0136 |    0.0169 |         0.625  |   1.3353 |           0.0054 |
|     2 |  17 |  0.0108 |    0.0278 |         0.5882 |   1.1742 |           0.0045 |
|     3 |  17 |  0.0062 |    0.0181 |         0.7059 |   0.5228 |           0.0026 |
|     4 |  17 |  0.0175 |    0.0099 |         0.7647 |   1.485  |           0.0073 |
|     5 |  17 |  0.0075 |    0.0141 |         0.7647 |   0.7527 |           0.0031 |
|     6 |  17 |  0.0084 |    0.0064 |         0.6471 |   0.8748 |           0.0035 |
|     7 |  17 |  0.0279 |    0.023  |         0.8824 |   4.0295 |           0.0116 |
|     8 |  17 |  0.0004 |    0.0029 |         0.5882 |   0.0394 |           0.0001 |
|     9 |  17 | -0.0051 |    0.0001 |         0.5294 |  -0.4743 |          -0.0021 |
|    10 |  17 |  0.0208 |    0.0236 |         0.5882 |   1.8163 |           0.0086 |
|    11 |  17 |  0.0273 |    0.0275 |         0.7647 |   3.1186 |           0.0113 |
|    12 |  17 |  0.0061 |    0.0104 |         0.6471 |   0.6551 |           0.0025 |

## Score por activo (top 10 / bottom 5)
| ticker   |   score |   tendencia |   contrarian |   drawdown |   mom_12_1 |   rsi |
|:---------|--------:|------------:|-------------:|-----------:|-----------:|------:|
| KO       |   57.47 |       92.31 |        45.93 |      -0.06 |       0.37 | 43.71 |
| MRK      |   56.83 |       85.85 |        50.83 |      -0.11 |       0.36 | 45.7  |
| AAPL     |   56.46 |       88.33 |        45.88 |      -0.06 |       0.29 | 44.1  |
| ABBV     |   56.14 |       95.36 |        35.46 |      -0.03 |       0.28 | 52.44 |
| CVX      |   55.82 |       93.17 |        36.59 |      -0.08 |       0.45 | 60.09 |
| XOM      |   55.36 |       84.96 |        44.6  |      -0.12 |       0.38 | 57.76 |
| JNJ      |   55.28 |       78.49 |        52.27 |      -0.1  |       0.31 | 42.59 |
| XLV      |   55.28 |       86.85 |        41.81 |      -0.05 |       0.18 | 48.37 |
| COST     |   55.26 |       90.46 |        37.21 |      -0.05 |       0.29 | 50.96 |
| PG       |   55.08 |       92.7  |        33.49 |      -0.03 |       0.23 | 49.75 |

| ticker   |   score |   tendencia |   contrarian |   drawdown |   mom_12_1 |   rsi |
|:---------|--------:|------------:|-------------:|-----------:|-----------:|------:|
| MCD      |   45.89 |       53.5  |        36.54 |      -0.13 |      -0.09 | 62.98 |
| GOOGL    |   44.68 |       21.92 |        69.96 |      -0.3  |      -0.04 | 46.75 |
| BAC      |   43.2  |       16.27 |        69.64 |      -0.27 |      -0.1  | 44.5  |
| NVDA     |   43.16 |        8.31 |        79.42 |      -0.44 |      -0.16 | 42.58 |
| GLD      |   42.93 |        9.71 |        76.51 |      -0.34 |      -0.17 | 40.75 |

## Limitantes
- Las etiquetas de régimen HMM son inestables entre reentrenamientos y el
  número de estados (3) es una elección, no un descubrimiento.
- La estacionalidad con ~17 observaciones por mes es probablemente ruido;
  entra encogida y con peso 10% como prior débil. Múltiples pruebas:
  probamos muchas señales/reglas; alguna parecerá funcionar por azar.
- Los proxies geopolíticos son indirectos (precios, no eventos): VIX, crédito,
  oro, petróleo, dólar y curva reaccionan a todo, no solo a geopolítica.
- El timing de mercado históricamente es muy difícil; reducir exposición
  recorta drawdown pero suele costar CAGR. Pesos del score = priors.
- Una sola fuente de datos (Yahoo), costos simplificados, sin impuestos.
- El pasado no predice el futuro; ningún score garantiza rendimientos.
