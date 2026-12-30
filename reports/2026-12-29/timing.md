# Adenda timing — Oportunidad de compra sobre el tiempo (corte 2026-12-29)

> Investigación educativa, no asesoría financiera personalizada. Score con
> pesos-prior documentados en `config.yaml`, no optimizados en muestra.
> Señales sin look-ahead; HMM reentrenado trimestralmente (expanding) con
> probabilidades filtradas. Series omitidas: ninguna.

## Lectura actual
- **Score de oportunidad SPY: 53.8/100** (percentil histórico 27 desde 2013-01-31).
- Componentes: tendencia 59, contrarian 37,
  régimen 54, estrés macro/geo 62,
  estacionalidad 58.
- Régimen HMM: calma 0.0%, transición 97.0%,
  estrés 3.0%. Estados (μ anual / vol anual):
  13%/10%, 19%/14%, 11%/29%.

## Validación walk-forward (2013-01-31 → 2026-12-29, costos 10 bps)
| regla           |     cagr |      vol |   sharpe |    maxdd |   retorno_total |   rotacion_mensual |   pct_invertido |   aportado |   valor_final |
|:----------------|---------:|---------:|---------:|---------:|----------------:|-------------------:|----------------:|-----------:|--------------:|
| buy_hold        |   0.1409 |   0.169  |   0.7567 |  -0.3372 |          5.2288 |             0      |          1      |        nan |           nan |
| escala_score    |   0.1157 |   0.1298 |   0.768  |  -0.2634 |          3.5694 |             0.0224 |          0.7929 |        nan |           nan |
| binaria_score   |   0.1152 |   0.1267 |   0.7799 |  -0.2331 |          3.5417 |             0.0808 |          0.8608 |        nan |           nan |
| tendencia_200ma |   0.0915 |   0.1249 |   0.6176 |  -0.2453 |          2.3723 |             0.1437 |          0.8505 |        nan |           nan |
| dca_fijo        | nan      | nan      | nan      | nan      |          2.2547 |           nan      |        nan      |     167000 |        543535 |
| dca_score       | nan      | nan      | nan      | nan      |          2.2811 |           nan      |        nan      |     181269 |        594757 |

**Veredicto honesto:** el timing NO aporta alfa fuera de muestra: a lo sumo recorta volatilidad/drawdown a costa de CAGR, con IC ~0 o negativo y quintiles no monótonos (Q1 rinde parecido a Q5 a 6m) (Sharpe escala 0.77 vs buy&hold
0.76; CAGR 11.6% vs 14.1%; maxDD
-26.3% vs -33.7%; exposición media 79%).
IC de Spearman score→forward: 1m -0.05, 3m -0.08, 6m -0.02
(etiquetas solapadas en 3/6m: significancia inflada, ver limitantes).

## Quintiles de score → retorno forward SPY
| score   |   ('fwd_1m', 'mean') |   ('fwd_1m', 'count') |   ('fwd_3m', 'mean') |   ('fwd_3m', 'count') |   ('fwd_6m', 'mean') |   ('fwd_6m', 'count') |
|:--------|---------------------:|----------------------:|---------------------:|----------------------:|---------------------:|----------------------:|
| Q1 bajo |               0.0125 |                    34 |               0.0362 |                    33 |               0.0801 |                    33 |
| Q2      |               0.0159 |                    33 |               0.0427 |                    32 |               0.0749 |                    32 |
| Q3      |               0.0045 |                    34 |               0.0286 |                    34 |               0.0573 |                    33 |
| Q4      |               0.0185 |                    33 |               0.0384 |                    33 |               0.0701 |                    32 |
| Q5 alto |               0.0148 |                    34 |               0.0217 |                    34 |               0.0771 |                    32 |

## Régimen dominante → retorno forward 3m (descriptivo)
|              |   mean |   median |   count |
|:-------------|-------:|---------:|--------:|
| p_calma      | 0.029  |   0.0378 |      79 |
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
|    12 |  17 |  0.0072 |    0.0104 |         0.7059 |   0.7703 |           0.003  |

## Score por activo (top 10 / bottom 5)
| ticker   |   score |   tendencia |   contrarian |   drawdown |   mom_12_1 |   rsi |
|:---------|--------:|------------:|-------------:|-----------:|-----------:|------:|
| MRK      |   63.44 |       87.08 |        49.42 |      -0.11 |       0.35 | 47.29 |
| KO       |   62.99 |       94.64 |        37.73 |      -0.04 |       0.42 | 51.93 |
| CVX      |   62.54 |       92.96 |        37.57 |      -0.08 |       0.47 | 60.17 |
| AAPL     |   62.51 |       91.75 |        38.93 |      -0.04 |       0.32 | 50.61 |
| XOM      |   62.08 |       83.96 |        46.5  |      -0.12 |       0.38 | 56.68 |
| JNJ      |   61.91 |       81.89 |        48.24 |      -0.09 |       0.35 | 46.81 |
| ACN      |   61.77 |       64.55 |        69.25 |      -0.4  |      -0.08 | 49.35 |
| ABBV     |   61.75 |       96.66 |        29    |      -0.02 |       0.31 | 60.09 |
| XLE      |   61.6  |       87.22 |        40.04 |      -0.09 |       0.42 | 59.16 |
| COST     |   61.57 |       91.53 |        34.52 |      -0.04 |       0.3  | 53.29 |

| ticker   |   score |   tendencia |   contrarian |   drawdown |   mom_12_1 |   rsi |
|:---------|--------:|------------:|-------------:|-----------:|-----------:|------:|
| SHY      |   50.15 |       53.86 |        24.5  |      -0    |       0.02 | 56.3  |
| GLD      |   49.56 |        7.8  |        79.11 |      -0.35 |      -0.2  | 36.89 |
| BAC      |   48.97 |       16.47 |        65.32 |      -0.26 |      -0.11 | 49.89 |
| GOOGL    |   48.73 |       14.16 |        67.03 |      -0.29 |      -0.12 | 50.03 |
| NVDA     |   48.71 |        5.69 |        77.49 |      -0.41 |      -0.21 | 46.24 |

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
