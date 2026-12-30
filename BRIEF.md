# Sistema Cuantitativo de Portafolios — Brief (2026-12-29)

Pedido de Fernando: entorno integral de Quantitative Research & Portfolio Optimization,
pipeline estadístico reproducible/auditable, actualización semanal. No un recomendador simple.
Principios: robustez > complejidad, sin look-ahead, costos reales, incertidumbre cuantificada,
comparar contra estrategias simples, sin operaciones reales automáticas sin autorización explícita.
Contenido educativo/de investigación; no asesoría financiera personalizada.

## Verificación de entorno (2026-12-29)
- Python 3.12.3; numpy 1.26.4, pandas 2.1.4, scipy 1.11.4 disponibles.
- No instalados: sklearn, statsmodels, arch, cvxpy, yfinance (instalar en venv del proyecto).
- Datos: Yahoo Finance chart API responde sin clave (probado con SPY). Stooq bloqueado por
  desafío JS. Fuente primaria v1: Yahoo (OHLCV + adjclose); validar contra segunda fuente
  cuando haya clave (Tiingo/Alpha Vantage) — decisión de Fernando.

## Fases propuestas
1. **v1 Núcleo estadístico** (primera entrega funcional): ingesta+validación, EDA completo
   (ratios, drawdown, JB/ADF/KPSS/Ljung-Box/ARCH-LM), covarianza Ledoit-Wolf/EWMA,
   optimizadores (min-var, max-Sharpe, risk parity, HRP, equal weight), riesgo
   (VaR/CVaR histórico+paramétrico+MC, contribuciones), Monte Carlo (normal, t-Student,
   block bootstrap; 50k), walk-forward con costos, ranking de activos, reporte semanal
   en espacio + dashboard. Benchmarks SPY/QQQ/equal-weight.
2. **v2 Modelos**: GARCH/EGARCH/GJR + DCC, HMM de regímenes, factores FF3/FF5/Carhart,
   Black-Litterman, mean-CVaR, Kelly restringido, Deflated Sharpe/PBO/CSCV.
3. **v3 ML/DL selectivo**: gradient boosting y un modelo de secuencia (PatchTST o Mamba)
   solo si baten fuera de muestra al núcleo; selección por evidencia, no por catálogo.
4. **Operación**: cron semanal tras cierre del viernes, historial de portafolios y
   recomendaciones, comparación pronóstico vs realizado.

## Decisiones pendientes de Fernando
- Universo inicial (¿ETFs US diversificados, acciones US, mezcla con BMV?).
- Capital de referencia y moneda (para montos y nº de acciones).
- Perfil de riesgo objetivo y restricciones (peso máx., sectores).
- ¿Clave de datos premium (Tiingo/Alpha Vantage) o solo Yahoo gratuito?

## Decisiones de Fernando (2026-12-29)
- Universo v1: **combinado** — ~18 ETFs diversificados EE. UU. + ~28 acciones mega-cap/defensivas.
  Solapamiento SPY/QQQ con mega-caps documentado; sleeves ETF-only y stocks-only como comparación.
- Restricciones: máx. 20% por acción, máx. 35% por ETF, long-only, totalmente invertido.
- Sesgo de supervivencia en selección de acciones: caveat prominente en reporte.

## Timing (2026-12-30, pedido de Fernando)
Score de oportunidad 0-100: tendencia/contrarian/régimen HMM 3 estados
(EM propio, probs filtradas, refit trimestral expanding)/estrés macro-geo por
proxies/estacionalidad encogida; pesos-prior en config. Primera lectura
(corte 2026-12-29): 53,8, percentil 27, régimen transición 97%.
Validación 2013-2026: sin alfa OOS (IC 1/3/6m −0,05/−0,08/−0,02; escala
Sharpe 0,77 vs BH 0,76 con CAGR 11,6% vs 14,1%, maxDD −26,3% vs −33,7%).
Variable de contexto/riesgo, no señal de compra demostrada.
