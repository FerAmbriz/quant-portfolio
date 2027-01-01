# Frontend — Sistema Cuantitativo de Portafolios

Publicación interactiva de investigación cuantitativa en Next.js
(App Router, TypeScript) con exportación estática para GitHub Pages:
`https://ferambriz.github.io/quant-portfolio/`.

Contenido educativo y de investigación; no es asesoría financiera
personalizada. El capital mostrado es ilustrativo.

## Diseño

- Tokens editoriales papel/tinta (`#FAF9F6` / `#111315`), hairlines de
  1px, paleta de datos sobria. Sin gradientes neón ni tarjetas genéricas.
- Newsreader + Inter + IBM Plex Mono vía `next/font/google`
  auto-hospedadas en build (cero llamadas en runtime);
  `tabular-nums lining-nums` en toda cifra.
- Movimiento `cubic-bezier(0.23, 1, 0.32, 1)`, 150–240 ms,
  `prefers-reduced-motion`, foco visible por teclado.
- Nav lateral 220px con scroll-spy (drawer en móvil), selector global
  de universo `etf_clean` / `combined`, tablas con sparkbars, orden,
  buscador y primera columna sticky en móvil.

## Gráficas D3

Suite de 10 visualizaciones en `components/charts/` (`infra.tsx` con
`useChartDimensions`, `ChartFrame`, `ChartTooltip`, ejes Tufte;
`ablation.tsx`, `risk.tsx`, `series.tsx`). D3 hace la matemática
(escalas, trazos, stack, bisector, Delaunay/Voronoi) importando
submódulos tree-shakeable; React renderiza el SVG declarativamente.

## Desarrollo y build

```bash
cd frontend
npm install
BASE_PATH= npm run dev          # sin prefijo en local
BASE_PATH=/quant-portfolio npm run build   # genera out/
```

## Flujo de datos

```
pipeline Python (run_weekly.py / run_timing.py)
        │  reports/<corte>/…
        ▼
scripts/export_frontend_data.py   (solo extensiones aditivas)
        │  escribe
        ▼
frontend/data/latest.json   ← única fuente de cifras de la página
        │  import en build
        ▼
app/page.tsx  →  out/index.html
```

- Ninguna cifra se escribe a mano en el frontend ni se inventan series:
  si un artefacto no existe en `reports/`, la gráfica degrada con nota
  explícita (p. ej. contribución al riesgo solo para el perfil
  moderado, sin fechas de excepciones VaR, sin densidad terminal MC).
- Si `latest.json` no trae bloque `v2`, la página compila y renderiza
  las secciones v1 sin NaN/undefined.
- Los campos `null` se muestran como «—» (formato es-MX en
  `lib/format.ts`).
