# Sistema Cuantitativo de Portafolios — v1

Pipeline de investigación cuantitativa y optimización de portafolios.
**Educativo/de investigación; no es asesoría financiera personalizada.**
Sin operaciones reales automáticas.

## Uso
```bash
python3 -m venv .venv
.venv/bin/pip install numpy pandas scipy scikit-learn statsmodels matplotlib pyyaml tabulate
.venv/bin/python run_weekly.py            # pipeline completo
.venv/bin/python run_weekly.py --skip-backtest
.venv/bin/python tests/smoke.py           # verificaciones de cordura
```
Salida en `reports/<fecha-corte>/`: `report.md`, tablas CSV, gráficos PNG,
`run_meta.json` (corte, semilla, hash de config). Datos crudos cacheados en
`data/raw/`, limpios en `data/clean/` (Yahoo Finance, adjclose).

## Módulos (`src/`)
- `data` ingesta/validación · `stats_eda` EDA y pruebas · `covariance`
  mu con shrinkage+momentum y covarianzas muestral/Ledoit-Wolf/EWMA ·
  `optimize` min-var, max-Sharpe, risk parity, HRP, max-diversificación,
  perfiles por utilidad con entropía · `risk` VaR/CVaR, estrés ·
  `montecarlo` normal/t-Student/block bootstrap (50k) · `backtest`
  walk-forward con costos y regímenes · `ranking` score y categorías ·
  `report` informe A–H.

## Supuestos v1 (editables en `config.yaml`)
Capital ilustrativo 100,000 USD; perfil moderado; máx. 20% acción / 35% ETF;
sector (acciones) ≤40%; costos 5 bps + slippage 5 bps; mu encogida 70% hacia
ancla 8% + tilt momentum 12-1, techo 16%.

## Limitaciones conocidas
Sesgo de supervivencia en acciones (mega-caps de hoy), doble exposición
SPY/QQQ ↔ mega-caps, datos gratuitos sin segunda fuente, sin factores/GARCH/
HMM (v2), sin impuestos.

## Timing / oportunidad de compra (2026-12-30)
`src/timing.py` + `run_timing.py`: score 0-100 mensual (tendencia, contrarian,
régimen HMM 3 estados con EM propio y probabilidades filtradas, estrés
macro/geopolítico por proxies de mercado, estacionalidad encogida), validación
walk-forward vs buy&hold/DCA y adenda `reports/<corte>/timing.md`.
Veredicto primera corrida (2013-2026): sin alfa de timing fuera de muestra;
recorta drawdown a costa de CAGR. Tests: `tests/smoke_timing.py`.
