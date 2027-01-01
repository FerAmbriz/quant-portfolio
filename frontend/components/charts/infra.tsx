"use client";
// Infraestructura compartida de gráficas D3 + React.
// D3 hace la matemática (escalas, trazos, Delaunay, bisector); React
// renderiza el SVG declarativamente. Sin cajas cerradas: solo eje base
// y cuadrícula horizontal tenue (Tufte).
import {
  useEffect, useLayoutEffect, useMemo, useRef, useState,
  type ReactNode, type RefObject,
} from "react";
import { scaleLinear, scaleTime, scaleBand, scaleLog } from "d3-scale";
import { line, area, stack, stackOffsetNone, curveMonotoneX } from "d3-shape";
import { extent, max, min, bisector, bin } from "d3-array";
import { Delaunay } from "d3-delaunay";
import { format } from "d3-format";
import { timeFormat } from "d3-time-format";

export {
  scaleLinear, scaleTime, scaleBand, scaleLog, line, area, stack,
  stackOffsetNone, curveMonotoneX, extent, max, min, bisector, bin,
  Delaunay, format, timeFormat,
};

export const C = {
  ink: "#111315", secondary: "#525866", metadata: "#767d8a",
  hairline: "rgba(15,23,42,0.08)", grid: "rgba(15,23,42,0.06)",
  accent: "#1d4ed8", benchmark: "#18181b", market: "#64748b",
  positive: "#15803d", alert: "#b45309", risk: "#b91c1c",
  teal: "#0f766e", indigo: "#4338ca", plum: "#7e22ce", bronze: "#9a3412",
};

export const STRATEGY_COLORS: Record<string, string> = {
  equal_weight: C.benchmark,
  perfil_moderado: C.accent,
  perfil_conservador: C.teal,
  perfil_agresivo: C.plum,
  hrp: C.indigo,
  risk_parity: C.bronze,
  min_varianza: C.market,
  max_sharpe: C.risk,
  max_diversificacion: C.positive,
  SPY: C.market,
  SPY_buy_hold: C.market,
  QQQ_buy_hold: "#94a3b8",
};
export const strategyColor = (id: string, i = 0): string =>
  STRATEGY_COLORS[id] ??
  [C.accent, C.teal, C.indigo, C.plum, C.bronze, C.positive, C.alert, C.market][i % 8];

export const SERIES_PALETTE = [
  "#1d4ed8", "#0f766e", "#4338ca", "#7e22ce", "#9a3412", "#15803d",
  "#b45309", "#64748b", "#0e7490", "#a21caf", "#65a30d", "#0369a1", "#c9c4b8",
];

export const isNum = (v: unknown): v is number =>
  typeof v === "number" && Number.isFinite(v);
export const fmtPct = (v: number | null | undefined, d = 1): string =>
  isNum(v) ? `${(v * 100).toFixed(d)}%` : "—";
export const fmtNum = (v: number | null | undefined, d = 2): string =>
  isNum(v) ? v.toFixed(d) : "—";
export const fmtSigned = (v: number | null | undefined, d = 2): string =>
  isNum(v) ? `${v >= 0 ? "+" : ""}${v.toFixed(d)}` : "—";
export const parseDate = (s: string): Date => new Date(`${s.slice(0, 10)}T00:00:00Z`);
export const fmtDate = timeFormat("%b %Y");
export const fmtDateFull = timeFormat("%d %b %Y");

/** Ancho responsivo con ResizeObserver; altura reservada (sin CLS). */
export function useChartDimensions<T extends HTMLElement>(height: number) {
  const ref = useRef<T | null>(null);
  const [width, setWidth] = useState(720);
  useLayoutEffect(() => {
    const el = ref.current;
    if (!el) return;
    const update = () => setWidth(Math.max(280, el.clientWidth));
    update();
    const ro = new ResizeObserver(update);
    ro.observe(el);
    return () => ro.disconnect();
  }, []);
  return { ref, width, height };
}

export interface TooltipRow { label: string; value: string; color?: string }
export interface TooltipState {
  x: number; y: number; title: string; rows: TooltipRow[];
}

/** Tooltip flotante que nunca se corta fuera del contenedor. */
export function ChartTooltip({
  tip, containerWidth,
}: { tip: TooltipState | null; containerWidth: number }) {
  if (!tip) return <div className="chart-tooltip" aria-hidden="true" />;
  const flip = tip.x > containerWidth - 300;
  return (
    <div
      className="chart-tooltip visible"
      style={{
        left: flip ? undefined : tip.x + 14,
        right: flip ? Math.max(0, containerWidth - tip.x + 14) : undefined,
        top: Math.max(0, tip.y - 10),
      }}
      role="status"
    >
      <div className="tt-title">{tip.title}</div>
      {tip.rows.map((r, i) => (
        <div className="tt-row" key={i}>
          {r.color && <span className="swatch" style={{ background: r.color }} />}
          <span>{r.label}</span>
          <span className="tt-val">{r.value}</span>
        </div>
      ))}
    </div>
  );
}

/** Marco editorial: título, lectura directa, leyenda, controles, fuente. */
export function ChartFrame({
  title, subtitle, footnote, controls, legend, children,
}: {
  title: string; subtitle?: string; footnote?: string;
  controls?: ReactNode; legend?: ReactNode; children: ReactNode;
}) {
  return (
    <figure className="chart-frame" style={{ margin: undefined }}>
      <div className="chart-head">
        <div>
          <div className="chart-title">{title}</div>
          {subtitle && <div className="chart-subtitle">{subtitle}</div>}
        </div>
        {controls && <div className="chart-controls">{controls}</div>}
      </div>
      {legend}
      {children}
      {footnote && <figcaption className="chart-foot">{footnote}</figcaption>}
    </figure>
  );
}

export function Legend({
  items, hidden, onToggle,
}: {
  items: { id: string; label: string; color: string; dashed?: boolean }[];
  hidden?: Set<string>;
  onToggle?: (id: string) => void;
}) {
  return (
    <div className="chart-legend">
      {items.map((it) => (
        <button
          key={it.id} type="button"
          className={`legend-item${hidden?.has(it.id) ? " off" : ""}`}
          onClick={onToggle ? () => onToggle(it.id) : undefined}
          aria-pressed={hidden ? !hidden.has(it.id) : undefined}
          style={{ cursor: onToggle ? "pointer" : "default" }}
        >
          <span
            className="swatch"
            style={{
              background: it.dashed
                ? `repeating-linear-gradient(to right, ${it.color} 0 5px, transparent 5px 9px)`
                : it.color,
            }}
          />
          {it.label}
        </button>
      ))}
    </div>
  );
}

/** Eje X numérico/temporal: solo etiquetas + línea base. */
export function AxisX({
  scale, y, ticks = 6, formatTick, label,
}: {
  scale: { ticks: (n?: number) => unknown[]; (v: never): number };
  y: number; ticks?: number;
  formatTick: (v: never) => string; label?: string;
}) {
  const vals = scale.ticks(ticks) as never[];
  return (
    <g className="axis" transform={`translate(0,${y})`}>
      <line x1={0} x2="100%" stroke={C.hairline} />
      {vals.map((v, i) => (
        <text key={i} x={(scale as (x: never) => number)(v)} y={16} textAnchor="middle">
          {formatTick(v)}
        </text>
      ))}
      {label && (
        <text className="axis-label" x="100%" y={32} textAnchor="end">{label}</text>
      )}
    </g>
  );
}

/** Cuadrícula horizontal tenue + etiquetas Y a la izquierda. */
export function GridY({
  scale, width, ticks = 5, formatTick,
}: {
  scale: { ticks: (n?: number) => number[]; (v: number): number };
  width: number; ticks?: number; formatTick: (v: number) => string;
}) {
  return (
    <g className="axis">
      {scale.ticks(ticks).map((v, i) => (
        <g key={i} transform={`translate(0,${scale(v)})`}>
          <line x1={0} x2={width} stroke={C.grid} />
          <text x={-8} y={3} textAnchor="end">{formatTick(v)}</text>
        </g>
      ))}
    </g>
  );
}

/** Etiquetas directas al final de curvas, con anti-colisión vertical. */
export function spreadLabels<T extends { y: number }>(items: T[], minGap = 15): T[] {
  const sorted = [...items].sort((a, b) => a.y - b.y);
  for (let i = 1; i < sorted.length; i++) {
    if (sorted[i].y - sorted[i - 1].y < minGap) {
      sorted[i] = { ...sorted[i], y: sorted[i - 1].y + minGap };
    }
  }
  return sorted;
}

/** Pointer -> coordenadas SVG, con rAF para series largas. */
export function usePointer(
  ref: RefObject<SVGSVGElement | null>,
  onMove: (x: number, y: number) => void,
  onLeave: () => void,
) {
  const raf = useRef(0);
  return {
    onPointerMove: (e: React.PointerEvent) => {
      const rect = ref.current?.getBoundingClientRect();
      if (!rect) return;
      const x = e.clientX - rect.left;
      const y = e.clientY - rect.top;
      cancelAnimationFrame(raf.current);
      raf.current = requestAnimationFrame(() => onMove(x, y));
    },
    onPointerLeave: () => { cancelAnimationFrame(raf.current); onLeave(); },
  };
}

export function useMemoDeep<T>(fn: () => T, deps: unknown[]): T {
  // eslint-disable-next-line react-hooks/exhaustive-deps
  return useMemo(fn, deps);
}

export function EmptyState({ children }: { children: ReactNode }) {
  return <div className="empty-state">{children}</div>;
}

export function useEffectOnce(fn: () => void) {
  const done = useRef(false);
  useEffect(() => {
    if (!done.current) { done.current = true; fn(); }
  }, [fn]);
}
