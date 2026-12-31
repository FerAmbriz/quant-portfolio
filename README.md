# Sistema Cuantitativo de Portafolios — v1 + v2 (fases 1-2)

Pipeline de investigación cuantitativa y optimización de portafolios.
**Educativo/de investigación; no es asesoría financiera personalizada.**
Sin operaciones reales automáticas.

## Uso
```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python run_weekly.py            # pipeline completo
.venv/bin/python run_weekly.py --skip-backtest
.venv/bin/python run_timing.py            # score de oportunidad + HMM
.venv/bin/python tests/smoke.py           # verificaciones de cordura
.venv/bin/python tests/smoke_timing.py
.venv/bin/python scripts/export_frontend_data.py  # -> frontend/data/latest.json
```
Salida en `reports/<fecha-corte>/`: `report.md`, tablas CSV, gráficos PNG,
`run_meta.json` (corte, semilla, hash de config). Datos crudos cacheados en
`data/raw/`, limpios en `data/clean/` (Yahoo Finance, adjclose).

## Universos (v2 fase 1)
La corrida semanal ejecuta **ambos** universos (`weekly_universes`):
- `combined` (principal, alimenta `latest.json`): 18 ETFs + 28 acciones,
  en `reports/<corte>/`. Comparable con v1; lleva sesgo de supervivencia.
- `etf_clean`: 18 ETFs sin acciones (SPY, IWM, EFA, EEM, SHY, IEF, TLT,
  TIP, LQD, HYG, GLD, DBC, VNQ, XLK, XLF, XLE, XLV, XLU), en
  `reports/<corte>/etf_clean/`. Sin doble exposición SPY/QQQ↔mega-caps.
`--universe combined|etf_clean|both` selecciona; `universe_mode` en config
es el principal. Topes consolidados: sector (ETF sectorial + acciones del
sector) ≤40%, clase de activo holgada, posición mínima 1% (0 o ≥1%).
Ablación acumulativa y veredictos: `reports/ablation_v2.md`
(`scripts/ablation_v2.py --phase N`).

## Módulos (`src/`)
- `data` ingesta/validación · `stats_eda` EDA y pruebas · `covariance`
  mu con shrinkage+momentum y covarianzas muestral/Ledoit-Wolf/EWMA ·
  `optimize` min-var, max-Sharpe, risk parity, HRP, max-diversificación,
  perfiles por utilidad con entropía · `risk` VaR/CVaR, estrés ·
  `montecarlo` normal/t-Student/block bootstrap recentrado al mismo mu
  (50k) · `backtest` walk-forward con deriva de pesos, costo por nocional
  operado, rf ^IRX histórica sin look-ahead, perfiles e IC95 pareado vs 1/N
  · `ranking` score y categorías ·
  `report` informe A–H.

## Estimación mu/Sigma (v2 fase 2)
Seleccionable en `config.yaml: estimation.*`; **defaults = v1**
(`mu_method: anchor8`, `cov_method: ledoit_wolf`) hasta que la ablación
OOS apoye cambiarlos en ambos universos. Opciones v2: priors por clase
(rf+5pp equity, rf+1pp bonds, rf+1.5pp long_bonds, rf+0.5pp oro/commod),
Black-Litterman (Pi=delta·Sigma·w_ref, w_ref equal/clase/risk-parity,
views momentum 12-1, Omega=diag(tau·P·Sigma·P')), compresión tanh suave
en vez del clip 16%, Sigma Marchenko-Pastur denoised, híbridos
EWMA/GARCH(1,1)+correlación denoised, y diagnóstico PCA factorial
(`pca_diagnostic.csv`). Veredicto y tablas: `reports/ablation_v2.md`.

## Supuestos v1 (editables en `config.yaml`)
Capital ilustrativo 100,000 USD; perfil moderado; máx. 20% acción / 35% ETF;
sector (acciones) ≤40% (también en HRP); costos (5+5) bps por operación sobre Σ|w_objetivo − w_derivado|; mu encogida 70% hacia
ancla 8% + tilt momentum 12-1, techo 16%.

## Limitaciones conocidas
Sesgo de supervivencia en acciones (mega-caps de hoy), doble exposición
SPY/QQQ ↔ mega-caps, datos gratuitos sin segunda fuente, sin factores/GARCH
(v2; el HMM entró vía timing), sin impuestos.

## Timing / oportunidad de compra (2026-12-30)
`src/timing.py` + `run_timing.py`: score 0-100 mensual (tendencia, contrarian,
régimen HMM 3 estados (features log-VIX + volatilidad realizada 21d) con EM propio y probabilidades filtradas, estrés
macro/geopolítico por proxies de mercado, estacionalidad encogida), validación
walk-forward vs buy&hold/DCA y adenda `reports/<corte>/timing.md`.
Veredicto primera corrida (2013-2026): sin alfa de timing fuera de muestra;
recorta drawdown a costa de CAGR. Tests: `tests/smoke_timing.py`.

## Frontend y despliegue (GitHub Pages)
Sitio público: https://ferambriz.github.io/quant-portfolio/
`frontend/` es una app Next.js (export estático, `basePath=/quant-portfolio`)
que renderiza solo salidas del pipeline desde `frontend/data/latest.json`,
generado por `scripts/export_frontend_data.py` a partir de `reports/<corte>/`.
Desarrollo local:
```bash
cd frontend && npm ci && BASE_PATH= npm run dev   # http://localhost:3000
BASE_PATH=/quant-portfolio npm run build          # export en frontend/out/
```

## Automatización (GitHub Actions)
- `.github/workflows/ci.yml`: en cada push a `main` y PR corre los smoke
  tests (pipeline + timing sin look-ahead), el exportador y el build del
  frontend.
- `.github/workflows/deploy.yml`: al cambiar `frontend/**` en `main`
  reconstruye y despliega en GitHub Pages con los datos ya commiteados.
- `.github/workflows/weekly.yml`: **viernes 22:30 UTC** (tras el cierre de
  EE. UU.) y manual (`workflow_dispatch`): descarga datos frescos de Yahoo
  (sin caché en el repo), corre `run_weekly.py` + `run_timing.py`, smoke
  tests, exporta `latest.json`, commitea `reports/` + datos (auditoría) y
  despliega el sitio actualizado.
- Ojo: GitHub pausa los workflows programados en repos públicos tras 60
  días sin actividad; un push o un run manual los reactiva. Yahoo puede
  limitar IPs de Actions: el fetcher reintenta con backoff y, si una serie
  de contexto/timing falla, se omite y se documenta.
