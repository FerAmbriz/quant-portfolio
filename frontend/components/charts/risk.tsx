"use client";
import { useMemo, useRef, useState } from "react";
import type { MonteCarlo } from "../../lib/data";
import { etiqueta } from "../../lib/data";
import { Segmented } from "../ui";
import {
  C, ChartFrame, ChartTooltip, EmptyState, GridY, Legend, area, bisector,
  curveMonotoneX, fmtDate, fmtNum, fmtPct, isNum, line, parseDate,
  scaleLinear, scaleLog, scaleTime, spreadLabels, strategyColor,
  useChartDimensions, usePointer, type TooltipState,
} from "./infra";

type Row = Record<string, number | string | null>;

/* 5a ─ Distribución de retornos OOS + líneas VaR/CVaR/EVT */
export function ReturnDistribution({
  hist, riesgo,
}: {
  hist: { n: number; desde: string; hasta: string; media_diaria: number | null; sigma_diaria: number | null; bordes: number[]; conteos: number[] } | null | undefined;
  riesgo: Record<string, unknown> | null;
}) {
  const height = 340;
  const { ref, width } = useChartDimensions<HTMLDivElement>(height);
  const [tip, setTip] = useState<TooltipState | null>(null);
  const m = { l: 48, r: 16, t: 26, b: 44 };
  const iw = Math.max(180, width - m.l - m.r), ih = height - m.t - m.b;
  const model = useMemo(() => {
    if (!hist || hist.bordes.length < 2) return null;
    const bins = hist.conteos.map((c, i) => ({
      x0: hist.bordes[i], x1: hist.bordes[i + 1], count: c,
      density: c / (hist.n * (hist.bordes[i + 1] - hist.bordes[i])),
    }));
    const mu = hist.media_diaria ?? 0, sigma = hist.sigma_diaria ?? 0.01;
    const normal = (x: number) =>
      Math.exp(-((x - mu) ** 2) / (2 * sigma * sigma)) / (sigma * Math.sqrt(2 * Math.PI));
    const curve = Array.from({ length: 121 }, (_, i) => {
      const x = hist.bordes[0] + (i / 120) * (hist.bordes[hist.bordes.length - 1] - hist.bordes[0]);
      return { x, y: normal(x) };
    });
    return { bins, curve, mu, sigma };
  }, [hist]);
  if (!model || !hist) {
    return <EmptyState>Sin histograma de retornos OOS exportado para este universo; no se inventa la distribución.</EmptyState>;
  }
  const x = scaleLinear().domain([hist.bordes[0], hist.bordes[hist.bordes.length - 1]]).range([0, iw]);
  const yMax = Math.max(...model.bins.map((b) => b.density), ...model.curve.map((c) => c.y)) * 1.12;
  const y = scaleLinear().domain([0, yMax]).range([ih, 0]);
  const r = (riesgo ?? {}) as Record<string, number | null>;
  const evt = (riesgo?.evt_pot_ventana ?? null) as Record<string, number | null> | null;
  const lines = [
    { label: "VaR 95%", v: r.var95_hist_1d, color: C.alert },
    { label: "CVaR 95%", v: r.cvar95_hist_1d, color: C.bronze },
    { label: "VaR 99%", v: r.var99_hist_1d, color: C.risk },
    { label: "CVaR 99%", v: r.cvar99_hist_1d, color: "#7f1d1d" },
    { label: "EVT-GPD 99%", v: evt?.var99_evt_1d, color: C.plum },
  ].filter((l) => isNum(l.v));
  const lineGen = line<{ x: number; y: number }>().x((d) => x(d.x)).y((d) => y(d.y)).curve(curveMonotoneX);
  return (
    <ChartFrame
      title="Distribución de retornos diarios OOS del perfil moderado y su cola izquierda"
      subtitle="La cola real es más pesada que la normal con la misma μ y σ: por eso el VaR paramétrico subestima la pérdida extrema."
      footnote={`Histograma: ${hist.n.toLocaleString("es-MX")} retornos diarios fuera de muestra (${hist.desde} → ${hist.hasta}), población walk-forward. Líneas VaR/CVaR/EVT: ventana de estimación del pipeline (población distinta, rotulada). Curva normal con μ y σ de la propia serie OOS exportada.`}
      legend={<Legend items={[
        { id: "hist", label: "Empírica OOS", color: C.accent },
        { id: "norm", label: "Normal (misma μ, σ)", color: C.market, dashed: true },
        ...lines.map((l) => ({ id: l.label, label: l.label, color: l.color })),
      ]} />}
    >
      <div className="chart-body" ref={ref}>
        <svg height={height} role="img" aria-label="Histograma de retornos con VaR y EVT">
          <g transform={`translate(${m.l},${m.t})`}>
            <GridY scale={y} width={iw} ticks={4} formatTick={(v) => fmtNum(v, 0)} />
            {model.bins.map((b, i) => (
              <rect key={i} x={x(b.x0) + 0.5} width={Math.max(1, x(b.x1) - x(b.x0) - 1)}
                y={y(b.density)} height={ih - y(b.density)}
                fill={b.x1 < 0 ? C.risk : C.accent} opacity={b.x1 < -0.01 ? 0.75 : 0.5}
                onPointerEnter={(e) => {
                  const rect = (e.currentTarget.ownerSVGElement as SVGSVGElement).getBoundingClientRect();
                  setTip({
                    x: e.clientX - rect.left, y: e.clientY - rect.top,
                    title: `Retorno diario ${fmtPct(b.x0, 2)} a ${fmtPct(b.x1, 2)}`,
                    rows: [{ label: "Días", value: String(b.count) },
                           { label: "Frecuencia", value: fmtPct(b.count / hist.n, 2) }],
                  });
                }}
                onPointerLeave={() => setTip(null)} />
            ))}
            <path d={lineGen(model.curve) ?? undefined} fill="none" stroke={C.market}
              strokeWidth={1.6} strokeDasharray="5 4" />
            {lines.map((l, i) => {
              const lx = x(-(l.v as number));
              if (lx < 0 || lx > iw) return null;
              return (
                <g key={l.label}>
                  <line x1={lx} x2={lx} y1={i * 13} y2={ih} stroke={l.color} strokeWidth={1.5} />
                  <text x={lx - 4} y={i * 13 + 10} textAnchor="end"
                    style={{ fontSize: 10.5, fontWeight: 600, fill: l.color }}>
                    {l.label} −{fmtPct(l.v, 2)}
                  </text>
                </g>
              );
            })}
            {x.ticks(7).map((v, i) => (
              <text key={i} x={x(v)} y={ih + 18} textAnchor="middle"
                style={{ fontFamily: "var(--font-mono)", fontSize: 10.5, fill: C.metadata }}>
                {fmtPct(v, 0)}
              </text>
            ))}
            <line x1={0} x2={iw} y1={ih} y2={ih} stroke={C.hairline} />
            <text className="axis-label" x={iw} y={ih + 36} textAnchor="end">Retorno diario del portafolio moderado (OOS)</text>
          </g>
        </svg>
        <ChartTooltip tip={tip} containerWidth={width} />
      </div>
    </ChartFrame>
  );
}

/* 5b ─ Atribución por factores + backtest VaR */
export function FactorBars({ factores }: { factores: Row[] }) {
  const [perfil, setPerfil] = useState("moderado");
  const rows = factores.filter((f) => f.perfil === perfil && isNum(f.share_varianza));
  const height = Math.max(150, rows.length * 34 + 60);
  const { ref, width } = useChartDimensions<HTMLDivElement>(height);
  const m = { l: width < 560 ? 118 : 190, r: 64, t: 10, b: 40 };
  const iw = Math.max(140, width - m.l - m.r);
  const vals = rows.map((r) => r.share_varianza as number);
  const x = scaleLinear()
    .domain([Math.min(0, ...vals) * 1.15, Math.max(0.1, ...vals) * 1.15]).range([0, iw]);
  if (!factores.length) return <EmptyState>Sin atribución por factores exportada.</EmptyState>;
  return (
    <ChartFrame
      title="Atribución de varianza por factores"
      subtitle="Qué parte del riesgo del perfil viene de mercado, duración, commodities, defensivos y residuo propio."
      footnote="Regresión sobre factores observables (SPY, IEF/TLT, DBC/XLE, XLP/XLU); shares pueden ser negativas si un factor cubre a otro. R² y alfa en la tabla de validación."
      controls={
        <Segmented ariaLabel="Perfil factores" value={perfil} onChange={setPerfil}
          options={[
            { value: "conservador", label: "Conservador" },
            { value: "moderado", label: "Moderado" },
            { value: "agresivo", label: "Agresivo" },
          ]} />
      }
    >
      <div className="chart-body" ref={ref}>
        <svg height={height} role="img" aria-label="Atribución de varianza por factores">
          <g transform={`translate(${m.l},${m.t})`}>
            {x.ticks(5).map((v, i) => (
              <g key={i} transform={`translate(${x(v)},0)`}>
                <line y1={0} y2={rows.length * 34} stroke={C.grid} />
                <text y={rows.length * 34 + 18} textAnchor="middle"
                  style={{ fontFamily: "var(--font-mono)", fontSize: 10.5, fill: C.metadata }}>{fmtPct(v, 0)}</text>
              </g>
            ))}
            <line x1={x(0)} x2={x(0)} y1={0} y2={rows.length * 34} stroke={C.hairline} />
            {rows.map((r, i) => {
              const v = r.share_varianza as number;
              const y = i * 34 + 8;
              return (
                <g key={String(r.factor)}>
                  <text x={-10} y={y + 13} textAnchor="end" style={{ fontSize: 12.5, fill: C.secondary }}>
                    {etiqueta(String(r.factor))}
                  </text>
                  <rect x={Math.min(x(0), x(v))} y={y} width={Math.max(1, Math.abs(x(v) - x(0)))}
                    height={17} rx={2} fill={v < 0 ? C.alert : C.teal} opacity={0.88} />
                  <text x={x(v) + (v < 0 ? -7 : 7)} y={y + 13} textAnchor={v < 0 ? "end" : "start"}
                    style={{ fontFamily: "var(--font-mono)", fontSize: 11.5, fill: C.secondary }}>
                    {fmtPct(v, 1)}
                  </text>
                </g>
              );
            })}
          </g>
        </svg>
      </div>
    </ChartFrame>
  );
}

export function VarBacktestPanel({ rows }: { rows: Row[] }) {
  const height = Math.max(170, rows.length * 44 + 70);
  const { ref, width } = useChartDimensions<HTMLDivElement>(height);
  const m = { l: width < 560 ? 128 : 210, r: 90, t: 12, b: 42 };
  const iw = Math.max(140, width - m.l - m.r);
  const maxV = Math.max(1, ...rows.flatMap((r) => [
    isNum(r.excepciones) ? r.excepciones : 0,
    isNum(r.excepciones_esperadas) ? r.excepciones_esperadas : 0,
  ])) * 1.15;
  const x = scaleLinear().domain([0, maxV]).range([0, iw]);
  if (!rows.length) return <EmptyState>Sin backtest de VaR exportado.</EmptyState>;
  return (
    <ChartFrame
      title="Backtest de VaR OOS: excepciones observadas vs esperadas"
      subtitle="Cobertura (Kupiec) aceptable; independencia (Christoffersen) rechazada: las violaciones se agrupan en crisis."
      footnote="Pronósticos rodantes ventana 756 días sobre el perfil moderado OOS. No hay fechas de excepciones en los artefactos: por eso no hay tira temporal de violaciones (no se inventa)."
      legend={<Legend items={[
        { id: "obs", label: "Observadas", color: C.risk },
        { id: "esp", label: "Esperadas", color: C.market },
      ]} />}
    >
      <div className="chart-body" ref={ref}>
        <svg height={height} role="img" aria-label="Backtest de VaR">
          <g transform={`translate(${m.l},${m.t})`}>
            {rows.map((r, i) => {
              const y = i * 44;
              const obs = isNum(r.excepciones) ? r.excepciones : 0;
              const esp = isNum(r.excepciones_esperadas) ? r.excepciones_esperadas : 0;
              return (
                <g key={i}>
                  <text x={-10} y={y + 16} textAnchor="end" style={{ fontSize: 12.5, fill: C.ink }}>
                    {etiqueta(String(r.metodo))} {fmtPct(isNum(r.nivel) ? r.nivel : null, 0)}
                  </text>
                  <text x={-10} y={y + 31} textAnchor="end"
                    style={{ fontFamily: "var(--font-mono)", fontSize: 10.5, fill: C.metadata }}>
                    Kupiec p={fmtNum(isNum(r.kupiec_p) ? r.kupiec_p : null, 3)} · Christ. p={fmtNum(isNum(r.christoffersen_p_ind) ? r.christoffersen_p_ind : null, 3)}
                  </text>
                  <rect x={0} y={y + 2} width={Math.max(1, x(obs))} height={13} rx={2} fill={C.risk} opacity={0.88} />
                  <rect x={0} y={y + 18} width={Math.max(1, x(esp))} height={13} rx={2} fill={C.market} opacity={0.65} />
                  <text x={x(obs) + 7} y={y + 13} style={{ fontFamily: "var(--font-mono)", fontSize: 11.5, fill: C.risk }}>{obs}</text>
                  <text x={x(esp) + 7} y={y + 29} style={{ fontFamily: "var(--font-mono)", fontSize: 11.5, fill: C.secondary }}>
                    {fmtNum(esp, 1)}
                  </text>
                </g>
              );
            })}
            <text className="axis-label" x={iw} y={rows.length * 44 + 24} textAnchor="end">
              Excepciones (días con pérdida &gt; VaR pronosticado)
            </text>
          </g>
        </svg>
      </div>
    </ChartFrame>
  );
}

/* 6 ─ Fan chart Monte Carlo + tira terminal de percentiles */
const MC_METHODS = [
  { value: "block_bootstrap", label: "Block bootstrap" },
  { value: "fhs_garch", label: "FHS GARCH" },
  { value: "t_student", label: "t-Student" },
  { value: "normal", label: "Normal" },
] as const;
const HORIZON_MONTHS: Record<string, number> = {
  "1_mes": 1, "3_meses": 3, "6_meses": 6, "12_meses": 12,
};
export function MonteCarloFan({ montecarlo }: { montecarlo: MonteCarlo[] }) {
  const [method, setMethod] = useState<string>("fhs_garch");
  const height = 370;
  const { ref, width } = useChartDimensions<HTMLDivElement>(height);
  const [tip, setTip] = useState<TooltipState | null>(null);
  const [hoverMonth, setHoverMonth] = useState<number | null>(null);
  const svgRef = useRef<SVGSVGElement>(null);
  const m = { l: 54, r: 92, t: 16, b: 44 };
  const iw = Math.max(180, width - m.l - m.r), ih = height - m.t - m.b;
  const nodes = useMemo(() => {
    const rows = montecarlo.filter((r) => r.metodo === method && HORIZON_MONTHS[r.horizonte]);
    const pts = rows.map((r) => ({
      month: HORIZON_MONTHS[r.horizonte],
      p5: r.p5, p25: r.p25, p50: r.p50, p75: r.p75, p95: r.p95,
      probPerdida: r.prob_perdida,
    })).sort((a, b) => a.month - b.month);
    return [{ month: 0, p5: 0, p25: 0, p50: 0, p75: 0, p95: 0, probPerdida: null as number | null },
      ...pts];
  }, [montecarlo, method]);
  const vals = nodes.flatMap((n) => [n.p5 ?? 0, n.p95 ?? 0]);
  const y = scaleLinear()
    .domain([Math.min(-0.05, ...vals) * 1.1, Math.max(0.1, ...vals) * 1.1]).range([ih, 0]);
  const x = scaleLinear().domain([0, 12]).range([0, iw]);
  const band = (lo: "p5" | "p25", hi: "p95" | "p75") =>
    area<typeof nodes[number]>().x((d) => x(d.month))
      .y0((d) => y(d[lo] ?? 0)).y1((d) => y(d[hi] ?? 0)).curve(curveMonotoneX)(nodes) ?? undefined;
  const median = line<typeof nodes[number]>().x((d) => x(d.month))
    .y((d) => y(d.p50 ?? 0)).curve(curveMonotoneX)(nodes) ?? undefined;
  const terminal = nodes[nodes.length - 1];
  const bisectMonth = useMemo(() => bisector<typeof nodes[number], number>((d) => d.month).center, []);
  const pointer = usePointer(svgRef, (px, py) => {
    const month = x.invert(px - m.l);
    const i = bisectMonth(nodes, month);
    const n = nodes[Math.max(0, Math.min(nodes.length - 1, i))];
    setHoverMonth(n.month);
    setTip({
      x: px, y: py, title: n.month === 0 ? "Hoy" : `Mes ${n.month} · ${etiqueta(method)}`,
      rows: [
        { label: "p95", value: fmtPct(n.p95, 1) },
        { label: "p75", value: fmtPct(n.p75, 1) },
        { label: "Mediana p50", value: fmtPct(n.p50, 1), color: C.accent },
        { label: "p25", value: fmtPct(n.p25, 1) },
        { label: "p5", value: fmtPct(n.p5, 1) },
        ...(n.probPerdida != null
          ? [{ label: "Prob. de pérdida", value: fmtPct(n.probPerdida, 1), color: C.risk }] : []),
      ],
    });
  }, () => { setTip(null); setHoverMonth(null); });
  if (nodes.length < 2) return <EmptyState>Sin percentiles Monte Carlo para este método.</EmptyState>;
  return (
    <ChartFrame
      title="Abanico Monte Carlo a 12 meses (retorno acumulado del perfil moderado)"
      subtitle="FHS GARCH es el motor más pesimista en cola. Los 4 motores comparten μ y vol del modelo (Fase 0: antes bootstrap/FHS usaban vol histórica y la comparación se confundía)."
      footnote="Nodos reales en 0/1/3/6/12 meses. Bootstrap escala desviaciones y FHS su vol incondicional a la vol del modelo (arranca en σ condicional escalada); IC95 de Monte Carlo de p5/mediana/prob. de pérdida en la tabla. Sin trayectorias guardadas: no se reconstruye una densidad ficticia."
      controls={
        <Segmented ariaLabel="Motor Monte Carlo" value={method} onChange={setMethod}
          options={MC_METHODS.filter((mm) => montecarlo.some((r) => r.metodo === mm.value))
            .map((mm) => ({ value: mm.value as string, label: mm.label }))} />
      }
      legend={<Legend items={[
        { id: "b1", label: "p5–p95", color: "rgba(29,78,216,0.25)" },
        { id: "b2", label: "p25–p75", color: "rgba(29,78,216,0.45)" },
        { id: "med", label: "Mediana", color: C.accent },
      ]} />}
    >
      <div className="chart-body" ref={ref}>
        <svg height={height} ref={svgRef} {...pointer} role="img" aria-label="Abanico Monte Carlo">
          <g transform={`translate(${m.l},${m.t})`}>
            <GridY scale={y} width={iw} formatTick={(v) => fmtPct(v, 0)} />
            <line x1={0} x2={iw} y1={y(0)} y2={y(0)} stroke={C.hairline} strokeWidth={1.2} />
            <path d={band("p5", "p95")} fill={C.accent} opacity={0.16} />
            <path d={band("p25", "p75")} fill={C.accent} opacity={0.30} />
            <path d={median} fill="none" stroke={C.accent} strokeWidth={2.2} />
            {nodes.map((n) => (
              <g key={n.month}>
                <circle cx={x(n.month)} cy={y(n.p50 ?? 0)} r={hoverMonth === n.month ? 5 : 3.4}
                  fill={C.accent} stroke="#fff" strokeWidth={1.2} />
                <text x={x(n.month)} y={ih + 18} textAnchor="middle"
                  style={{ fontFamily: "var(--font-mono)", fontSize: 10.5, fill: C.metadata }}>
                  {n.month === 0 ? "hoy" : `${n.month}m`}
                </text>
              </g>
            ))}
            {hoverMonth != null && (
              <line x1={x(hoverMonth)} x2={x(hoverMonth)} y1={0} y2={ih}
                stroke={C.metadata} strokeDasharray="3 3" />
            )}
            {/* Tira terminal de percentiles acoplada al eje derecho */}
            {terminal && (
              <g transform={`translate(${iw + 26},0)`}>
                <text x={0} y={-4} style={{ fontSize: 10.5, fill: C.metadata }}>12m</text>
                <line x1={10} x2={10} y1={y(terminal.p5 ?? 0)} y2={y(terminal.p95 ?? 0)}
                  stroke={C.accent} strokeWidth={7} opacity={0.22} strokeLinecap="round" />
                <line x1={10} x2={10} y1={y(terminal.p25 ?? 0)} y2={y(terminal.p75 ?? 0)}
                  stroke={C.accent} strokeWidth={7} opacity={0.45} strokeLinecap="round" />
                <circle cx={10} cy={y(terminal.p50 ?? 0)} r={4.6} fill={C.accent} stroke="#fff" strokeWidth={1.2} />
                {([["p95", terminal.p95], ["p50", terminal.p50], ["p5", terminal.p5]] as const).map(([lab, v]) => (
                  <text key={lab} x={24} y={y(v ?? 0) + 4}
                    style={{ fontFamily: "var(--font-mono)", fontSize: 10.5, fill: C.secondary }}>
                    {lab} {fmtPct(v, 0)}
                  </text>
                ))}
              </g>
            )}
            <text className="axis-label" x={iw} y={ih + 36} textAnchor="end">Horizonte</text>
          </g>
        </svg>
        <ChartTooltip tip={tip} containerWidth={width} />
      </div>
    </ChartFrame>
  );
}

/* 7 ─ Riqueza + drawdown sincronizados */
export function WealthDrawdown({
  equity, spyMonthly,
}: {
  equity: { fechas: string[]; series: Record<string, (number | null)[]>; drawdown: Record<string, (number | null)[]> } | null | undefined;
  spyMonthly?: { fechas: string[]; spy: (number | null)[] } | null;
}) {
  const [logScale, setLogScale] = useState<"lineal" | "log">("lineal");
  const [hidden, setHidden] = useState<Set<string>>(new Set([
    "min_varianza", "max_diversificacion", "perfil_conservador", "perfil_agresivo",
  ]));
  const height = 470;
  const { ref, width } = useChartDimensions<HTMLDivElement>(height);
  const [tip, setTip] = useState<TooltipState | null>(null);
  const [hoverDate, setHoverDate] = useState<Date | null>(null);
  const svgRef = useRef<SVGSVGElement>(null);
  const m = { l: 54, r: width < 640 ? 16 : 118, t: 14, b: 40 };
  const iw = Math.max(180, width - m.l - m.r);
  const wealthH = 272, ddH = 118, gap = 26;

  const model = useMemo(() => {
    if (!equity || !equity.fechas.length) return null;
    const dates = equity.fechas.map(parseDate);
    const ids = Object.keys(equity.series);
    const series = ids.map((id) => ({
      id, label: etiqueta(id), color: strategyColor(id),
      wealth: equity.series[id].map((v) => (isNum(v) ? v * 100 : null)),
      dd: (equity.drawdown[id] ?? []).map((v) => (isNum(v) ? v : null)),
    }));
    // SPY mensual normalizado a 100 en su primera fecha (nota al pie).
    let spy: { dates: Date[]; wealth: (number | null)[] } | null = null;
    if (spyMonthly && spyMonthly.fechas.length) {
      const first = spyMonthly.spy.find((v) => isNum(v) && v > 0);
      if (first) {
        spy = {
          dates: spyMonthly.fechas.map(parseDate),
          wealth: spyMonthly.spy.map((v) => (isNum(v) ? (v / first) * 100 : null)),
        };
      }
    }
    return { dates, series, spy };
  }, [equity, spyMonthly]);

  const visible = model?.series.filter((s) => !hidden.has(s.id)) ?? [];
  const x = scaleTime()
    .domain(model ? [model.dates[0], model.dates[model.dates.length - 1]] : [new Date(), new Date()])
    .range([0, iw]);
  const wealthVals = visible.flatMap((s) => s.wealth.filter(isNum));
  const yW = (logScale === "log" ? scaleLog() : scaleLinear())
    .domain(logScale === "log"
      ? [Math.max(10, Math.min(...wealthVals, 100) * 0.85), Math.max(...wealthVals, 110) * 1.1]
      : [0, Math.max(...wealthVals, 110) * 1.05])
    .range([wealthH, 0]);
  const ddVals = visible.flatMap((s) => s.dd.filter(isNum));
  const yD = scaleLinear().domain([Math.min(-0.05, ...ddVals) * 1.08, 0]).range([ddH, 0]);

  const pathFor = (dates: Date[], vals: (number | null)[], yScale: (v: number) => number) =>
    line<{ d: Date; v: number | null }>()
      .defined((p) => p.v != null && (logScale !== "log" || (p.v as number) > 0))
      .x((p) => x(p.d)).y((p) => yScale(p.v as number))(
        dates.map((d, i) => ({ d, v: vals[i] }))) ?? undefined;
  const ddArea = (s: typeof visible[number]) =>
    area<{ d: Date; v: number | null }>()
      .defined((p) => p.v != null)
      .x((p) => x(p.d)).y0(yD(0)).y1((p) => yD(p.v as number))(
        (model?.dates ?? []).map((d, i) => ({ d, v: s.dd[i] }))) ?? undefined;

  const bisectDate = useMemo(() => bisector<Date, Date>((d) => d).center, []);
  const pointer = usePointer(svgRef, (px, py) => {
    if (!model) return;
    const date = x.invert(px - m.l);
    const i = Math.max(0, Math.min(model.dates.length - 1, bisectDate(model.dates, date)));
    setHoverDate(model.dates[i]);
    const rows = visible.map((s) => ({
      label: s.label,
      value: `$${fmtNum(s.wealth[i], 0)} · DD ${fmtPct(s.dd[i], 1)}`,
      color: s.color, sort: s.wealth[i] ?? -Infinity,
    })).sort((a, b) => b.sort - a.sort).map(({ sort, ...r }) => r);
    setTip({ x: px, y: py, title: model.dates[i].toISOString().slice(0, 10), rows });
  }, () => { setTip(null); setHoverDate(null); });

  if (!model) return <EmptyState>Sin curvas de riqueza OOS exportadas para este universo.</EmptyState>;
  const endLabels = spreadLabels(visible.map((s) => {
    const last = [...s.wealth].reverse().find(isNum) ?? 100;
    return { id: s.id, label: s.id === "equal_weight" ? "1/N" : s.label, color: s.color, y: yW(last), value: last };
  }), 16);
  return (
    <ChartFrame
      title="Crecimiento de $100 fuera de muestra y drawdown sincronizado"
      subtitle="Los optimizadores recortan la caída (panel inferior) a costa de CAGR (panel superior): ese es el intercambio, sin maquillaje."
      footnote="Series semanales walk-forward, costos incluidos, rebalanceo mensual con no-trade τ=5%. SPY mensual normalizado a 100 en su primera fecha disponible (inicio distinto al panel: referencia, no comparación exacta)."
      controls={
        <Segmented ariaLabel="Escala riqueza" value={logScale} onChange={setLogScale}
          options={[{ value: "lineal", label: "Lineal" }, { value: "log", label: "Log" }]} />
      }
      legend={
        <Legend
          items={[
            ...model.series.map((s) => ({ id: s.id, label: s.id === "equal_weight" ? "1/N" : s.label, color: s.color })),
            ...(model.spy ? [{ id: "__spy", label: "SPY (mensual)", color: C.market, dashed: true }] : []),
          ]}
          hidden={hidden}
          onToggle={(id) => {
            if (id === "__spy") return;
            setHidden((h) => { const n = new Set(h); if (n.has(id)) n.delete(id); else n.add(id); return n; });
          }}
        />
      }
    >
      <div className="chart-body" ref={ref}>
        <svg height={height} ref={svgRef} {...pointer} role="img"
          aria-label="Curvas de riqueza y drawdown sincronizadas">
          <g transform={`translate(${m.l},${m.t})`}>
            <GridY scale={yW as never} width={iw} formatTick={(v) => `$${fmtNum(v, 0)}`} />
            {model.spy && (
              <path d={pathFor(model.spy.dates, model.spy.wealth, (v) => yW(v))}
                fill="none" stroke={C.market} strokeWidth={1.4} strokeDasharray="5 4" opacity={0.8} />
            )}
            {visible.map((s) => (
              <path key={s.id} d={pathFor(model.dates, s.wealth, (v) => yW(v))}
                fill="none" stroke={s.color}
                strokeWidth={s.id === "equal_weight" || s.id === "perfil_moderado" ? 2.2 : 1.5}
                opacity={0.92} />
            ))}
            {width >= 640 && endLabels.map((l) => (
              <text key={l.id} className="direct-label" x={iw + 9} y={l.y + 4} fill={l.color}>
                {l.label} ${fmtNum(l.value, 0)}
              </text>
            ))}
            <g transform={`translate(0,${wealthH + gap})`}>
              <GridY scale={yD} width={iw} ticks={3} formatTick={(v) => fmtPct(v, 0)} />
              {visible.map((s) => (
                <path key={s.id} d={ddArea(s)} fill={s.color}
                  opacity={s.id === "perfil_moderado" ? 0.30 : 0.13} />
              ))}
              {visible.map((s) => (
                <path key={`l-${s.id}`} d={pathFor(model.dates, s.dd, (v) => yD(v))}
                  fill="none" stroke={s.color} strokeWidth={1.2} opacity={0.85} />
              ))}
              <line x1={0} x2={iw} y1={0} y2={0} stroke={C.hairline} />
              <text className="axis-label" x={-44} y={-6}>Drawdown</text>
            </g>
            {x.ticks(6).map((d, i) => (
              <text key={i} x={x(d)} y={wealthH + gap + ddH + 20} textAnchor="middle"
                style={{ fontFamily: "var(--font-mono)", fontSize: 10.5, fill: C.metadata }}>
                {fmtDate(d)}
              </text>
            ))}
            {hoverDate && (
              <line x1={x(hoverDate)} x2={x(hoverDate)} y1={0} y2={wealthH + gap + ddH}
                stroke={C.metadata} strokeDasharray="3 3" />
            )}
          </g>
        </svg>
        <ChartTooltip tip={tip} containerWidth={width} />
      </div>
    </ChartFrame>
  );
}
