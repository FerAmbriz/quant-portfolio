// Gráficas SVG hechas a mano (sin librería): deterministas, se renderizan en
// el servidor y no necesitan JavaScript en el cliente.
import type { ReactNode } from "react";

export const PALETA = [
  "#0f766e", "#b45309", "#1d4ed8", "#be185d",
  "#6d28d9", "#374151", "#15803d", "#0369a1",
];

const W = 720;
const PAD = { l: 52, r: 12, t: 10, b: 26 };

function escala(vals: number[], min?: number, max?: number) {
  let lo = min ?? Math.min(...vals);
  let hi = max ?? Math.max(...vals);
  if (!Number.isFinite(lo)) lo = 0;
  if (!Number.isFinite(hi)) hi = 1;
  if (hi === lo) { hi += 1; lo -= 1; }
  const pad = (hi - lo) * 0.06;
  if (min === undefined) lo -= pad;
  if (max === undefined) hi += pad;
  return { lo, hi };
}

function Ejes({
  h, lo, hi, fmt, xLabels,
}: {
  h: number; lo: number; hi: number;
  fmt: (v: number) => string; xLabels: [string, string, string];
}) {
  const ticks = [0, 0.25, 0.5, 0.75, 1].map((f) => lo + f * (hi - lo));
  const y = (v: number) => PAD.t + (1 - (v - lo) / (hi - lo)) * (h - PAD.t - PAD.b);
  return (
    <g fontSize="11" fill="#5b6472">
      {ticks.map((t, i) => (
        <g key={i}>
          <line x1={PAD.l} x2={W - PAD.r} y1={y(t)} y2={y(t)} stroke="#e3e7ee" />
          <text x={PAD.l - 6} y={y(t) + 4} textAnchor="end">{fmt(t)}</text>
        </g>
      ))}
      {lo < 0 && hi > 0 && (
        <line x1={PAD.l} x2={W - PAD.r} y1={y(0)} y2={y(0)} stroke="#9aa4b2" strokeDasharray="3 3" />
      )}
      <text x={PAD.l} y={h - 6}>{xLabels[0]}</text>
      <text x={W / 2} y={h - 6} textAnchor="middle">{xLabels[1]}</text>
      <text x={W - PAD.r} y={h - 6} textAnchor="end">{xLabels[2]}</text>
    </g>
  );
}

export interface Serie {
  nombre: string;
  color: string;
  valores: (number | null)[];
  ancho?: number;
  guiones?: string;
}

export function LineChart({
  series, etiquetasX, fmt, alto = 280, min, max, titulo,
}: {
  series: Serie[]; etiquetasX: string[]; fmt: (v: number) => string;
  alto?: number; min?: number; max?: number; titulo: string;
}) {
  const n = Math.max(...series.map((s) => s.valores.length), 1);
  const todos = series.flatMap((s) => s.valores.filter((v): v is number => v != null));
  const { lo, hi } = escala(todos, min, max);
  const x = (i: number) => PAD.l + (i / Math.max(n - 1, 1)) * (W - PAD.l - PAD.r);
  const y = (v: number) => PAD.t + (1 - (v - lo) / (hi - lo)) * (alto - PAD.t - PAD.b);
  const path = (vals: (number | null)[]) => {
    let d = "";
    let abierto = false;
    vals.forEach((v, i) => {
      if (v == null || !Number.isFinite(v)) { abierto = false; return; }
      d += `${abierto ? "L" : "M"}${x(i).toFixed(1)},${y(v).toFixed(1)} `;
      abierto = true;
    });
    return d;
  };
  const mid = etiquetasX[Math.floor(etiquetasX.length / 2)] ?? "";
  return (
    <figure className="chart">
      <svg viewBox={`0 0 ${W} ${alto}`} role="img" aria-label={titulo} className="chart-svg">
        <Ejes h={alto} lo={lo} hi={hi} fmt={fmt}
          xLabels={[etiquetasX[0] ?? "", mid, etiquetasX[etiquetasX.length - 1] ?? ""]} />
        {series.map((s) => (
          <path key={s.nombre} d={path(s.valores)} fill="none" stroke={s.color}
            strokeWidth={s.ancho ?? 1.8} strokeDasharray={s.guiones} strokeLinejoin="round" />
        ))}
      </svg>
      <figcaption className="legend">
        {series.map((s) => (
          <span key={s.nombre}><i style={{ background: s.color }} />{s.nombre}</span>
        ))}
      </figcaption>
    </figure>
  );
}

/** Bandas de percentiles (p5–p95 y p25–p75) + mediana, por horizonte. */
export function BandChart({
  puntos, fmt, titulo,
}: {
  puntos: { etiqueta: string; p5: number; p25: number; p50: number; p75: number; p95: number }[];
  fmt: (v: number) => string; titulo: string;
}) {
  const alto = 280;
  const { lo, hi } = escala(puntos.flatMap((p) => [p.p5, p.p95]));
  const x = (i: number) => PAD.l + (i / Math.max(puntos.length - 1, 1)) * (W - PAD.l - PAD.r);
  const y = (v: number) => PAD.t + (1 - (v - lo) / (hi - lo)) * (alto - PAD.t - PAD.b);
  const banda = (a: (p: typeof puntos[number]) => number, b: (p: typeof puntos[number]) => number) =>
    puntos.map((p, i) => `${i ? "L" : "M"}${x(i).toFixed(1)},${y(a(p)).toFixed(1)}`).join(" ") +
    " " + [...puntos].reverse().map((p, i) =>
      `L${x(puntos.length - 1 - i).toFixed(1)},${y(b(p)).toFixed(1)}`).join(" ") + " Z";
  const linea = (f: (p: typeof puntos[number]) => number) =>
    puntos.map((p, i) => `${i ? "L" : "M"}${x(i).toFixed(1)},${y(f(p)).toFixed(1)}`).join(" ");
  return (
    <figure className="chart">
      <svg viewBox={`0 0 ${W} ${alto}`} role="img" aria-label={titulo} className="chart-svg">
        <Ejes h={alto} lo={lo} hi={hi} fmt={fmt}
          xLabels={[puntos[0]?.etiqueta ?? "", puntos[Math.floor(puntos.length / 2)]?.etiqueta ?? "",
            puntos[puntos.length - 1]?.etiqueta ?? ""]} />
        <path d={banda((p) => p.p95, (p) => p.p5)} fill="#0f766e" opacity="0.14" />
        <path d={banda((p) => p.p75, (p) => p.p25)} fill="#0f766e" opacity="0.22" />
        <path d={linea((p) => p.p50)} fill="none" stroke="#0f766e" strokeWidth="2.4" />
        {puntos.map((p, i) => (
          <circle key={p.etiqueta} cx={x(i)} cy={y(p.p50)} r="3.5" fill="#0f766e" />
        ))}
      </svg>
      <figcaption className="legend">
        <span><i style={{ background: "#0f766e" }} />Mediana (p50)</span>
        <span><i style={{ background: "#99d5cd" }} />p25–p75</span>
        <span><i style={{ background: "#d7ece9" }} />p5–p95</span>
      </figcaption>
    </figure>
  );
}

export interface PuntoScatter {
  nombre: string; x: number; y: number; color: string; rombo?: boolean;
}

export function Scatter({
  puntos, fmtX, fmtY, ejeX, ejeY, titulo,
}: {
  puntos: PuntoScatter[]; fmtX: (v: number) => string; fmtY: (v: number) => string;
  ejeX: string; ejeY: string; titulo: string;
}) {
  const alto = 320;
  const ex = escala(puntos.map((p) => p.x));
  const ey = escala(puntos.map((p) => p.y));
  const x = (v: number) => PAD.l + ((v - ex.lo) / (ex.hi - ex.lo)) * (W - PAD.l - PAD.r);
  const y = (v: number) => PAD.t + (1 - (v - ey.lo) / (ey.hi - ey.lo)) * (alto - PAD.t - PAD.b);
  return (
    <figure className="chart">
      <svg viewBox={`0 0 ${W} ${alto}`} role="img" aria-label={titulo} className="chart-svg">
        <Ejes h={alto} lo={ey.lo} hi={ey.hi} fmt={fmtY}
          xLabels={[fmtX(ex.lo), ejeX, fmtX(ex.hi)]} />
        {puntos.map((p) =>
          p.rombo ? (
            <path key={p.nombre} fill={p.color} stroke="#fff"
              d={`M${x(p.x)},${y(p.y) - 8} L${x(p.x) + 8},${y(p.y)} L${x(p.x)},${y(p.y) + 8} L${x(p.x) - 8},${y(p.y)} Z`} />
          ) : (
            <circle key={p.nombre} cx={x(p.x)} cy={y(p.y)} r="6" fill={p.color} stroke="#fff" />
          ),
        )}
        {puntos.map((p) => (
          <text key={`t-${p.nombre}`} x={x(p.x) + 10} y={y(p.y) + 4} fontSize="11.5" fill="#242b36">
            {p.nombre}
          </text>
        ))}
      </svg>
      <figcaption className="legend">
        <span>Eje horizontal: {ejeX} · Eje vertical: {ejeY} · ◆ = perfil, ● = optimizador</span>
      </figcaption>
    </figure>
  );
}

/** Barras divergentes (valores positivos y negativos) con etiquetas. */
export function DivergingBars({
  datos, fmt, titulo,
}: {
  datos: { etiqueta: string; valor: number | null }[];
  fmt: (v: number) => string; titulo: string;
}) {
  const alto = 260;
  const vals = datos.map((d) => d.valor ?? 0);
  const { lo, hi } = escala([...vals, 0]);
  const anchoBarra = (W - PAD.l - PAD.r) / datos.length;
  const y = (v: number) => PAD.t + (1 - (v - lo) / (hi - lo)) * (alto - PAD.t - PAD.b);
  return (
    <figure className="chart">
      <svg viewBox={`0 0 ${W} ${alto}`} role="img" aria-label={titulo} className="chart-svg">
        <Ejes h={alto} lo={lo} hi={hi} fmt={fmt} xLabels={["", "", ""]} />
        {datos.map((d, i) => {
          const v = d.valor ?? 0;
          const bx = PAD.l + i * anchoBarra + anchoBarra * 0.18;
          const bw = anchoBarra * 0.64;
          return (
            <g key={d.etiqueta}>
              <rect x={bx} width={bw} y={Math.min(y(v), y(0))}
                height={Math.max(Math.abs(y(v) - y(0)), 1)}
                fill={v >= 0 ? "#0f766e" : "#b91c1c"} rx="2" />
              <text x={bx + bw / 2} y={alto - 8} textAnchor="middle" fontSize="11" fill="#5b6472">
                {d.etiqueta}
              </text>
            </g>
          );
        })}
      </svg>
    </figure>
  );
}

/** Lista de barras horizontales (HTML, accesible y responsive). */
export function HBars({
  datos, fmt, max,
}: {
  datos: { etiqueta: string; valor: number | null; nota?: string }[];
  fmt: (v: number) => string; max?: number;
}) {
  const tope = max ?? Math.max(...datos.map((d) => Math.abs(d.valor ?? 0)), 0.0001);
  return (
    <div className="hbars">
      {datos.map((d) => (
        <div className="hbar" key={d.etiqueta}>
          <span className="hbar-label">{d.etiqueta}</span>
          <span className="hbar-track">
            <span className="hbar-fill"
              style={{ width: `${Math.min(Math.abs(d.valor ?? 0) / tope, 1) * 100}%` }} />
          </span>
          <span className="hbar-value">
            {d.valor == null ? "—" : fmt(d.valor)}
            {d.nota ? <small> {d.nota}</small> : null}
          </span>
        </div>
      ))}
    </div>
  );
}

export function ChartNote({ children }: { children: ReactNode }) {
  return <p className="chart-note">{children}</p>;
}
