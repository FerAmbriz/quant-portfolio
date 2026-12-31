import type { ReactNode } from "react";

export function Section({
  id, titulo, intro, children,
}: {
  id: string; titulo: string; intro?: ReactNode; children: ReactNode;
}) {
  return (
    <section id={id} className="section">
      <h2>{titulo}</h2>
      {intro ? <div className="intro">{intro}</div> : null}
      {children}
    </section>
  );
}

/** Tabla con desplazamiento horizontal en móvil. */
export function Table({
  headers, children, caption,
}: {
  headers: string[]; children: ReactNode; caption?: string;
}) {
  return (
    <div className="table-wrap">
      <table>
        {caption ? <caption>{caption}</caption> : null}
        <thead>
          <tr>{headers.map((h) => <th key={h} scope="col">{h}</th>)}</tr>
        </thead>
        <tbody>{children}</tbody>
      </table>
    </div>
  );
}

export function Stat({
  etiqueta, valor, nota,
}: {
  etiqueta: string; valor: string; nota?: string;
}) {
  return (
    <div className="stat">
      <span className="stat-label">{etiqueta}</span>
      <span className="stat-value">{valor}</span>
      {nota ? <span className="stat-note">{nota}</span> : null}
    </div>
  );
}

export function Callout({
  tono = "info", children,
}: {
  tono?: "info" | "warn" | "bad"; children: ReactNode;
}) {
  return <div className={`callout callout-${tono}`}>{children}</div>;
}

/**
 * Bloque expandible nativo (<details>, sin JS): fórmulas, un extracto corto
 * del código real del pipeline y las limitantes destacadas.
 */
export function MathBlock({
  formulas, codigo, archivo, limitantes, comoLeer,
}: {
  formulas: string[];
  codigo: string;
  archivo: string;
  limitantes: string[];
  comoLeer?: string;
}) {
  return (
    <details className="math-block">
      <summary>∑ Matemáticas, código y limitantes</summary>
      <div className="math-body">
        <h4>Fórmulas</h4>
        {formulas.map((f) => (
          <p className="formula" key={f}>{f}</p>
        ))}
        {comoLeer ? (
          <>
            <h4>Cómo leerlo</h4>
            <p>{comoLeer}</p>
          </>
        ) : null}
        <h4>Código real (extracto de <code>{archivo}</code>)</h4>
        <pre><code>{codigo}</code></pre>
        <h4>Limitantes</h4>
        <div className="limitantes">
          <ul>
            {limitantes.map((l) => <li key={l}>{l}</li>)}
          </ul>
        </div>
      </div>
    </details>
  );
}
