"use client";
// Renderizado matemático con KaTeX (CSS/fuentes del paquete, auto-
// hospedadas en build; static export compatible). Antes las fórmulas
// eran texto Unicode plano en un bloque serif y se veían colapsadas
// en una línea: fracciones, sumas y subíndices sin estructura.
// KaTeX emite MathML + anotación TeX para accesibilidad.
import katex from "katex";
import { useMemo } from "react";

function render(tex: string, displayMode: boolean): string {
  return katex.renderToString(tex, {
    displayMode,
    throwOnError: false,
    strict: false,
    trust: false,
  });
}

/** Ecuación en bloque: centrada, con scroll horizontal contenido
 *  en móvil (nunca desborda la página). */
export function DisplayMath({ tex, label }: { tex: string; label?: string }) {
  const html = useMemo(() => render(tex, true), [tex]);
  return (
    <div
      className="math-display"
      role="math"
      aria-label={label ?? tex}
      dangerouslySetInnerHTML={{ __html: html }}
    />
  );
}

/** Matemática en línea dentro de un párrafo o tooltip. */
export function InlineMath({ tex, label }: { tex: string; label?: string }) {
  const html = useMemo(() => render(tex, false), [tex]);
  return (
    <span
      className="math-inline"
      role="math"
      aria-label={label ?? tex}
      dangerouslySetInnerHTML={{ __html: html }}
    />
  );
}
