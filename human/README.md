# Notas humanas (human-in-the-loop)

`notes.json` (opcional, commit manual de Fernando o de Muse con su
aprobación) guarda el export del panel de notas del dashboard:
tesis, catalizadores, riesgos, convicción, dimensiones cualitativas y
views tipo Black-Litterman (P/Q/Ω de diseño), con historial y
timestamps inmutables.

Reglas:
- El pipeline cuantitativo **nunca** lee este archivo para calcular
  pesos, mu, Sigma ni ninguna métrica. Solo la evaluación
  retrospectiva de views puede leerlo (retorno realizado vs Q, hit
  rate, Brier, calibración), sin información posterior a la fecha de
  creación de cada view.
- En la primera versión el criterio humano es informativo: no
  modifica pesos automáticamente.
- Sin credenciales: el dashboard es estático (GitHub Pages); la
  captura vive en localStorage del navegador y este archivo es el
  respaldo auditable opcional.

Esquema: ver `frontend/components/human.tsx` (tipos `HumanStore`) y
`reports/arquitectura_dashboard_v3.md` §6.
