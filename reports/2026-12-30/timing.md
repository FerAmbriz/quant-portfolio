# Adenda timing — Oportunidad de compra sobre el tiempo (corte 2026-12-30)

> Investigación educativa, no asesoría financiera personalizada. Score con
> pesos-prior documentados en `config.yaml`, no optimizados en muestra.
> Señales sin look-ahead; HMM reentrenado trimestralmente (expanding) con
> probabilidades filtradas. Series omitidas: ninguna.

## Lectura actual
- **Score de oportunidad SPY: 53.8/100** (percentil histórico 27 desde 2013-01-31).
- Componentes: tendencia 57, contrarian 41,
  régimen 55, estrés macro/geo 58,
  estacionalidad 58.
- Régimen HMM: calma 0.0%, transición 99.1%,
  estrés 0.9%. Estados (μ anual / vol anual):
  13%/10%, 18%/14%, 11%/29%.

## Validación walk-forward (2013-01-31 → 2026-12-30, costos 10 bps)
| regla           |     cagr |      vol |   sharpe |    maxdd |   retorno_total |   rotacion_mensual |   pct_invertido |   aportado |   valor_final |
|:----------------|---------:|---------:|---------:|---------:|----------------:|-------------------:|----------------:|-----------:|--------------:|
| buy_hold        |   0.1401 |   0.1689 |   0.7528 |  -0.3372 |          5.1753 |             0      |          1      |        nan |           nan |
| escala_score    |   0.1151 |   0.1298 |   0.7642 |  -0.2634 |          3.5404 |             0.0224 |          0.7928 |        nan |           nan |
| binaria_score   |   0.1148 |   0.1267 |   0.7773 |  -0.2331 |          3.5226 |             0.0808 |          0.8607 |        nan |           nan |
| tendencia_200ma |   0.0908 |   0.1249 |   0.6124 |  -0.2453 |          2.3433 |             0.1437 |          0.8505 |        nan |           nan |
| dca_fijo        | nan      | nan      | nan      | nan      |          2.2267 |           nan      |        nan      |     167000 |        538857 |
| dca_score       | nan      | nan      | nan      | nan      |          2.2528 |           nan      |        nan      |     181269 |        589638 |

**Veredicto honesto:** el timing NO aporta alfa fuera de muestra: a lo sumo recorta volatilidad/drawdown a costa de CAGR, con IC ~0 o negativo y quintiles no monótonos (Q1 rinde parecido a Q5 a 6m) (Sharpe escala 0.76 vs buy&hold
0.75; CAGR 11.5% vs 14.0%; maxDD
-26.3% vs -33.7%; exposición media 79%).
IC de Spearman score→forward: 1m -0.05, 3m -0.08, 6m -0.02
(etiquetas solapadas en 3/6m: significancia inflada, ver limitantes).

## Quintiles de score → retorno forward SPY
| score   |   ('fwd_1m', 'mean') |   ('fwd_1m', 'count') |   ('fwd_3m', 'mean') |   ('fwd_3m', 'count') |   ('fwd_6m', 'mean') |   ('fwd_6m', 'count') |
|:--------|---------------------:|----------------------:|---------------------:|----------------------:|---------------------:|----------------------:|
| Q1 bajo |               0.0123 |                    34 |               0.0362 |                    33 |               0.0801 |                    33 |
| Q2      |               0.0156 |                    33 |               0.0427 |                    32 |               0.0749 |                    32 |
| Q3      |               0.0045 |                    34 |               0.0286 |                    34 |               0.057  |                    33 |
| Q4      |               0.0185 |                    33 |               0.0381 |                    33 |               0.0701 |                    32 |
| Q5 alto |               0.0148 |                    34 |               0.0214 |                    34 |               0.0771 |                    32 |

## Régimen dominante → retorno forward 3m (descriptivo)
|              |   mean |   median |   count |
|:-------------|-------:|---------:|--------:|
| p_calma      | 0.0288 |   0.0378 |      79 |
| p_estres     | 0.0353 |   0.0406 |      35 |
| p_transicion | 0.0386 |   0.0367 |      52 |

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
|    12 |  17 |  0.0066 |    0.0104 |         0.6471 |   0.7145 |           0.0028 |

## Score por activo (top 10 / bottom 5)
| ticker   |   score |   tendencia |   contrarian |   drawdown |   mom_12_1 |   rsi |
|:---------|--------:|------------:|-------------:|-----------:|-----------:|------:|
| MRK      |   62.92 |       86.11 |        51    |      -0.11 |       0.36 | 45.63 |
| KO       |   62.79 |       93.76 |        40.81 |      -0.05 |       0.39 | 48.78 |
| AAPL     |   62.32 |       89.59 |        43.67 |      -0.05 |       0.3  | 46.15 |
| CVX      |   62.18 |       91.74 |        40.3  |      -0.09 |       0.46 | 57.28 |
| ABBV     |   61.85 |       96.16 |        33.12 |      -0.03 |       0.3  | 55.16 |
| XOM      |   61.46 |       82.46 |        48.29 |      -0.13 |       0.38 | 54.57 |
| JNJ      |   61.33 |       80.05 |        50.64 |      -0.09 |       0.33 | 44.32 |
| COST     |   61.13 |       90.71 |        36.3  |      -0.05 |       0.29 | 51.67 |
| XLE      |   61.09 |       85.58 |        42.54 |      -0.1  |       0.42 | 56.45 |
| XLV      |   61.07 |       88.5  |        38.77 |      -0.04 |       0.19 | 51.59 |

| ticker   |   score |   tendencia |   contrarian |   drawdown |   mom_12_1 |   rsi |
|:---------|--------:|------------:|-------------:|-----------:|-----------:|------:|
| GOOGL    |   50.21 |       20.28 |        69.75 |      -0.3  |      -0.06 | 47.28 |
| GLD      |   49.48 |        9.6  |        79.43 |      -0.35 |      -0.17 | 36.07 |
| SHY      |   48.89 |       53.85 |        21.21 |      -0    |       0.01 | 60.62 |
| BAC      |   48.84 |       16.45 |        67.7  |      -0.27 |      -0.11 | 46.92 |
| NVDA     |   48.68 |        6.75 |        79.03 |      -0.43 |      -0.19 | 43.64 |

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
