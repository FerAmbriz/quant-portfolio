# Frontend — Sistema Cuantitativo de Portafolios

Página única en Next.js (App Router, TypeScript) con exportación estática,
pensada para GitHub Pages como *project site*:
`https://ferambriz.github.io/quant-portfolio/`.

Contenido educativo y de investigación; no es asesoría financiera
personalizada. El capital mostrado es ilustrativo.

## Desarrollo

```bash
cd frontend
npm install
BASE_PATH= npm run dev   # sin el prefijo /quant-portfolio en local
```

Sin `BASE_PATH`, el sitio se sirve bajo `/quant-portfolio`, igual que en
GitHub Pages (`basePath` por defecto en `next.config.mjs`).

## Build

```bash
cd frontend
npm install
npm run build   # genera out/ (exportación estática, trailingSlash)
```

Requisitos: Node 24 / npm 10 (versiones fijadas exactas en `package.json`:
Next 15.5.9, React 19.1.0, TypeScript 5.8.3; `package-lock.json` incluido).
Sin fuentes ni CDN externos: la build funciona sin red una vez instaladas
las dependencias, y las gráficas son SVG hechos a mano (sin librería de
charts ni JavaScript de cliente, salvo los `<details>` nativos).

## Flujo de datos

```
pipeline Python (run_weekly.py / run_timing.py)
        │  reports/<corte>/…
        ▼
scripts/export_frontend_data.py
        │  escribe
        ▼
frontend/data/latest.json   ← única fuente de cifras de la página
        │  import en build (server component)
        ▼
app/page.tsx  →  out/index.html
```

- Ninguna cifra se escribe a mano en el frontend: todo se renderiza desde
  `data/latest.json` (ver tipos en `lib/data.ts`). El texto de metodología y
  limitantes sigue `README.md`, `BRIEF.md` y los informes de `reports/`.
- Para actualizar el sitio: regenerar `data/latest.json` con el script de
  exportación y volver a compilar/desplegar. No editar el JSON a mano.
- Los campos `null` del JSON se muestran como «—» (formato es-MX en
  `lib/format.ts`).

## Estructura

- `app/page.tsx` — secciones: resumen, perfiles, optimizadores, riesgo,
  Monte Carlo, walk-forward, ranking, timing, metodología y apéndice, con
  bloques expandibles «∑ Matemáticas, código y limitantes» por sección.
- `app/layout.tsx` — `lang="es-419"`, metadatos.
- `app/globals.css` — estilos (pila de fuentes del sistema, responsive,
  tablas con scroll horizontal en móvil).
- `components/charts.tsx` — gráficas SVG: líneas, bandas de percentiles,
  scatter riesgo-retorno, barras divergentes y horizontales.
- `components/ui.tsx` — sección, tabla, estadística, callout y bloque
  matemático expandible.
- `lib/data.ts` — tipos y etiquetas en español de los ids del pipeline.
- `lib/format.ts` — formato de números es-MX seguro ante `null`.

## Despliegue

La publicación en GitHub Pages la gestiona el flujo del repositorio
(workflow fuera de esta carpeta); este frontend solo produce `out/`.
