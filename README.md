# Sistema Cuantitativo de Portafolios — v2

Pipeline de investigación cuantitativa y optimización de portafolios.
**Educativo/de investigación; no es asesoría financiera personalizada.**
Sin operaciones reales automáticas.

**Veredicto v2 (ablación fases 1-5, `reports/ablation_v2.md`):** equal
weight (1/N) sigue ganando en Sharpe fuera de muestra en ambos universos
(combined 0.960 y etf_clean 0.623 en la ablación tau=0; con no-trade
adoptado, 0.981/0.642) y **ningún método de complejidad lo superó de
forma significativa** (IC95 block/estacionario incluyen 0; en etf_clean
ningún DSR llega a 0.95 con el conteo honesto del registro, N=195 ensayos; el N=35 anterior subestimaba la selección, ver Fase 0 abajo). Los defaults se quedan en v1
donde faltó evidencia. Solo entraron dos cambios con evidencia: HRP
exento de posición mínima (fase 3) y zona no-trade τ=5% (fase 5).
Candidatos no demostrados: cvxpy γ_turnover=0.02 y NCO.
Corrida fase 6 (corte 2026-12-31, descarga fresca sin fallback,
no-trade τ=5%): combined 1/N Sharpe OOS 0.978 vs moderado 0.753;
etf_clean 1/N 0.595 vs moderado 0.557 (OOS semanal etf_clean desde
2013 y combined desde 2016: no comparable entre universos; la
comparación con OOS común es la ablación).

## Fase 0 v3 — correcciones de auditoría + registro (2026-12-31)

Auditoría completa en `reports/auditoria_v3.md`. Correcciones (con tests
de regresión en `tests/unit_fase0.py`, corridos por `tests/smoke.py`):
HMM en espacio logarítmico con piso de varianza relativo (antes: probs
NaN ante outlier + varianza colapsada); una sola implementación GARCH
(`src/garch.py`, pronóstico con sigma2_T filtrada; antes
`covariance.garch_vols` usaba la varianza muestral); BL sin views
devuelve cov_posterior=(1+tau)Sigma como declara su fórmula;
`_apply_caps` verifica factibilidad/convergencia y lanza en vez de
renormalizar violando topes; recorte PSD reporta magnitud (log +
`psd_clip_report`); una estrategia infactible en walk-forward (p. ej.
mean-CVaR) queda registrada como fallida (NaN + motivo) sin abortar la
corrida ni inventar pesos.

**Turnover = una vía** en todo el sistema: media mensual de (1/2)Σ|Δw|
× 12. Los valores históricos no cambian; la ablación v2 los declaraba
Σ|Δw| por error (eso sería el doble). Costos sobre el nocional Σ|Δw|.

**Registro de experimentos** (`src/registry.py`,
`reports/experiment_registry.jsonl`, append-only): backfill histórico
de 287 entradas (ablación 153, sleeves/ventanas 86, PR B CAPM 48) =
**195 ensayos distintos** deduplicados por configuración canónica
(re-evaluar un baseline no cuenta dos veces; fallidos/descartados sí;
cota inferior: la exploración pre-registro no está). La corrida semanal
añade entradas `live` idempotentes. El DSR lee N y V del registro y
reporta el legacy N=35 al lado: combined 1/N 0.992→0.922, moderado
0.953→0.757; etf_clean 1/N 0.925→0.582, moderado 0.903→0.526, SPY
0.979→0.789 (corte 2026-12-31). **Ningún DSR llega a 0.95 con el conteo
honesto.**

**Monte Carlo comparable**: los 4 métodos comparten mu y vol del
portafolio (bootstrap escala desviaciones; FHS escala omega/sigma_next
para igualar su vol incondicional a la del modelo, preservando el
arranque condicional). Cada fila trae `base_vol`, vol objetivo e IC95
de Monte Carlo (binomial/estadístico de orden) para prob. de pérdida,
p5 y mediana.

## Fase V v3 — validación avanzada (2026-12-31)

`src/validation.py`: purged CV con embargo, CPCV (45 splits/9 caminos,
estabilidad entre particiones; no sustituye el walk-forward
cronológico), PBO por CSCV (Bailey et al., S=16, 12,870 combinaciones)
y nested walk-forward de τ (selección solo con años previos al fold
externo). Diagnóstico experimental, sin cambio de defaults. Corte
2026-12-31: **PBO combined 0.508, etf_clean 0.894** —en el universo
limpio, elegir la mejor estrategia en media historia casi garantiza
quedar bajo la mediana en la otra mitad—; nested eligió τ=10% en el
100% de folds y superó al fijo τ=5% fuera de la selección, pero es el
borde de la rejilla y **no se adopta** (ampliarla sería snooping).
Registro: 315 entradas / **199 ensayos**; DSR sigue <0.95 en todo.
Detalle en `reports/ablation_v2.md` (sección Fase V) y
`validation_avanzada.json` por universo.

## Dashboard fases C-G — Asset-Level + human-in-the-loop (2026-12-31)

Arquitectura 00-10 (Resumen, Construcción, Estimación, Riesgo, Monte
Carlo, OOS, Validación, Regímenes, **Asset-Level Research**, Registro,
Apéndice) conservando la identidad editorial clara. Ficha por activo
(`src/asset_level.py` -> `frontend/data/assets.json`, carga diferida):
identidad/ADV, descomposición μ anchor8 + estimadores alternativos no
aditivos, riesgo individual VaR/CVaR/EVT, factores **proxy** con
SE/IC (no Fama-French formal), rolling mensual causal, posición y
contrafactual leave-one-out in-sample moderado (directo vs
reoptimizado). Market cap/industria/posterior bayesiano: no
disponibles, rotulados, nunca inventados. Nombres de activos: tabla
curada en `config.yaml:asset_names`, pendiente revisión de Fernando.
Explicabilidad: ficha de 5 bloques por algoritmo y tooltip técnico
por variable (`frontend/components/explain.tsx`).
Human-in-the-loop híbrido: notas/views en localStorage + export/import
JSON + commit opcional a `human/notes.json` (ver `human/README.md`);
v1 informativo, **no modifica pesos** y el pipeline nunca lo lee
(test de consistencia). Views BL P/Q/Ω de diseño con
Ω=(σ/√horizonte)²·(1−c)/c documentada; evaluación retrospectiva sin
look-ahead. Registro navegable en la sección 09 (315 entradas/199
ensayos). Detalle y limitaciones: `reports/arquitectura_dashboard_v3.md`.

## Uso
```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python run_weekly.py            # pipeline completo, ambos universos
.venv/bin/python run_weekly.py --fresh    # fuerza descarga Yahoo (fallback caché)
.venv/bin/python run_weekly.py --skip-backtest
.venv/bin/python run_timing.py            # regímenes/riesgo dinámico + score legado
.venv/bin/python tests/smoke.py           # verificaciones + unitarios v2/Fase 0
.venv/bin/python scripts/backfill_registry.py  # backfill histórico del registro (idempotente)
.venv/bin/python tests/smoke_timing.py    # sin look-ahead (truncamiento)
.venv/bin/python scripts/check_weights.py # suma/topes/sin polvo en perfiles
.venv/bin/python scripts/export_frontend_data.py  # -> frontend/data/latest.json
.venv/bin/python scripts/ablation_v2.py --phase 5 # ablación por fase (lenta)
```
Salida en `reports/<fecha-corte>/` (combined) y
`reports/<fecha-corte>/etf_clean/`: `report.md` (secciones A-I),
tablas CSV, `weights_oos/` (serie de pesos por estrategia),
`validation.json` (DSR, estacionario, breakeven, backtest VaR, EVT,
factores, IC ranking), gráficos PNG y `run_meta.json` (corte, semilla,
hash de config, parámetros v2). Datos crudos cacheados en `data/raw/`,
limpios en `data/clean/` (Yahoo Finance, adjclose).

## Universos (v2 fase 1)
La corrida semanal ejecuta **ambos** universos (`weekly_universes`):
- `combined` (principal, alimenta las claves v1 de `latest.json`):
  18 ETFs + 28 acciones, en `reports/<corte>/`. Comparable con v1;
  lleva sesgo de supervivencia y doble exposición SPY/QQQ↔mega-caps.
- `etf_clean`: 18 ETFs sin acciones (SPY, IWM, EFA, EEM, SHY, IEF, TLT,
  TIP, LQD, HYG, GLD, DBC, VNQ, XLK, XLF, XLE, XLV, XLU), en
  `reports/<corte>/etf_clean/`. Referencia limpia para juzgar métodos
  (aunque sus 18 ETFs también se eligieron con retrospectiva).
`--universe combined|etf_clean|both` selecciona. Topes consolidados:
sector (ETF sectorial + acciones del sector) ≤40%, clase de activo
holgada, posición mínima 1% (0 o ≥1%, HRP exento), σ_target=10%.

## Arquitectura y defaults v2
Seleccionable en `config.yaml`; **defaults = v1 salvo evidencia OOS**
(registro y criterios pre-declarados en `reports/ablation_v2.md`):

| Pieza | Default | Opciones ablacionadas |
|---|---|---|
| μ | `anchor8` (media encogida 70% a 8% + momentum 12-1, techo 16%) | priors por clase, Black-Litterman (Π=δΣw_ref, views momentum, Ω=diag(τPΣP')), compresión tanh |
| Σ | `ledoit_wolf` | Marchenko-Pastur denoised, híbridos EWMA/GARCH(1,1)+correlación denoised, diagnóstico PCA |
| Motor | `slsqp` (utilidad+entropía) | cvxpy utilidad −γ_L2‖w‖²−γ_turn‖w−w_prev‖₁ (γ_turn=0.02 elegido por turnover), robusto SOCP κ=1, mean-CVaR 95%, NCO por clusters |
| Régimen | apagado | HMM multivariado filtrado (log-VIX, vol21, crédito HYG/IEF, curva, absorción), Σ_t=Σ p_kΣ_k, vol targeting s=min(1,10%/σ_p) a SHY |
| Rebalanceo | no-trade τ=5% | τ∈{0,2%,5%} ablacionado; operar solo si max\|w_deriv−w_obj\|>τ |
| Validación | DSR con N/V del registro de experimentos (N=195 al 2026-12-31; legacy N=35 al lado), bootstrap estacionario, breakeven vs 1/N | PBO/CPCV/purged/nested Fase V (diagnóstico) |
| Riesgo | VaR hist/param + EVT POT-GPD + factores proxy | backtest causal Kupiec/Christoffersen |
| Monte Carlo | normal/t/bootstrap/FHS GARCH (50k, mismo μ **y misma vol del modelo**, IC95 MC) | FHS EWMA opcional; `mc_align_vol_model=false` = vol histórica bootstrap/FHS (etiquetado) |
| Ranking | score documentado + IC/ICIR causal | IC≈0: diagnóstico, no señal |

Módulos (`src/`): `data` ingesta/validación · `stats_eda` EDA/pruebas ·
`covariance` μ/Σ v1+v2 · `optimize` SLSQP/HRP/topes · `optimize_cvxpy`
cvxpy/robusto/mean-CVaR/NCO · `regime` HMM multivariado/Σ régimen/vol
target · `timing` score legado + HMM · `risk` VaR/EVT/factores/estrés ·
`garch` GARCH(1,1) único compartido · `registry` registro de experimentos JSONL · `montecarlo` normal/t/bootstrap/FHS · `backtest` walk-forward con
deriva, no-trade, DSR, bootstrap estacionario, breakeven · `ranking`
score + IC · `report` informe A-I.

## Supuestos (editables en `config.yaml`)
Capital ilustrativo 100,000 USD; perfil moderado (λ=8; conservador 20,
agresivo 3); máx. 20% acción / 35% ETF; costos (5+5) bps sobre
Σ|w_objetivo − w_derivado|; semilla 20261229; rf ^IRX histórica causal
en backtest. Ningún rendimiento esperado está garantizado.

## Regímenes y score legado (antes "timing/oportunidad")
`src/regime.py` + `src/timing.py` + `run_timing.py`: probabilidades de
régimen filtradas (nunca suavizadas, refit trimestral expanding) y score
0-100 de contexto con pesos-prior. **Veredicto: sin alfa fuera de
muestra demostrada** (IC ~0 o negativo, quintiles no monótonos; escalar
exposición recorta drawdown a costa de CAGR). Se reporta como contexto
de riesgo, no como señal de compra. Tests de truncamiento en
`tests/smoke_timing.py`.

## Frontend y despliegue (GitHub Pages)
Sitio público: https://ferambriz.github.io/quant-portfolio/
`frontend/` es Next.js (export estático, `basePath=/quant-portfolio`)
que renderiza `frontend/data/latest.json` y, bajo demanda, `frontend/data/assets.json` (fichas por activo). El JSON conserva las
claves v1 y añade el bloque `v2` (defaults, ambos universos con
motores, validación fase 5, ablación fases 1-5); el exportador tolera
reportes v1 sin bloque v2 y la página degrada a v1 si el JSON es viejo.
```bash
cd frontend && npm ci && BASE_PATH= npm run dev   # http://localhost:3000
BASE_PATH=/quant-portfolio npm run build          # export en frontend/out/
```

## Automatización (GitHub Actions)
- `.github/workflows/ci.yml`: en push a `main` y PR corre smoke tests
  (pipeline + timing sin look-ahead + unitarios v2 con cvxpy), el
  exportador y el build del frontend. Python 3.12; `cvxpy==1.8.2` tiene
  wheel manylinux cp312 (CLARABEL incluido), verificado en fase 3.
- `.github/workflows/deploy.yml`: al cambiar `frontend/**` en `main`
  reconstruye y despliega en GitHub Pages con los datos commiteados.
- `.github/workflows/weekly.yml`: **viernes 22:30 UTC** y manual:
  descarga datos frescos de Yahoo (sin caché en el repo), corre
  `run_weekly.py` (ambos universos) + `run_timing.py`, smoke tests,
  exporta `latest.json`, commitea `reports/` + datos y despliega.
  **Runtime medido (2026-12-31, local 1.5 CPU):** `run_weekly.py
  --fresh` 27m34s (ambos universos, 8 walk-forwards) + `run_timing.py
  --fresh` 1m22s + smoke ~26s + build ~15s. El timeout del workflow es
  60 min: cabe, pero con margen justo si Yahoo va lento o Actions
  rinde menos por núcleo; subirlo a 90 min es la mitigación barata.
  Si Yahoo limita IPs de Actions, el fetcher reintenta con backoff,
  cae a caché si existe (registrado en `run_meta.json:data_sources`)
  y las series de contexto que fallen se omiten y documentan.
- Ojo: GitHub pausa los workflows programados en repos públicos tras
  60 días sin actividad; un push o un run manual los reactiva.

## Limitaciones conocidas
Sesgo de supervivencia en combined (etf_clean lo evita, con selección
retrospectiva de ETFs), doble exposición SPY/QQQ↔mega-caps, una sola
trayectoria OOS (DSR corrige selección, no supervivencia ni régimen
futuro), μ frágil, factores proxy ETF (no Fama-French), GARCH
univariado sin DCC, etiquetas de régimen frágiles, EVT con pocas
excedencias, datos gratuitos sin segunda fuente, sin impuestos.
