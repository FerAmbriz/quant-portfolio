"use client";
import { useMemo, useRef, useState } from "react";
import type { FilaAblacion, Asignacion, Cartera, BacktestRow } from "../../lib/data";
import { etiqueta } from "../../lib/data";
import { Segmented } from "../ui";
import {
  C, ChartFrame, ChartTooltip, Delaunay, EmptyState, GridY, Legend,
  fmtNum, fmtPct, fmtSigned, isNum, scaleBand, scaleLinear, strategyColor,
  useChartDimensions, usePointer, type TooltipState,
} from "./infra";

const ETAPA_LABEL: Record<string, string> = {
  v1_baseline: "v1 baseline",
};
export function etapaLabel(etapa: string): string {
  if (ETAPA_LABEL[etapa]) return ETAPA_LABEL[etapa];
  return etapa
    .replace(/^fase(\d)_/, "Fase $1 · ")
    .replace(/combined/g, "combined").replace(/etf_clean/g, "etf_clean")
    .replace(/_topes$/, " · topes consolidados")
    .replace(/_lw_anchor8$/, " · Ledoit-Wolf + ancla 8%")
    .replace(/_bl_mp$/, " · Black-Litterman + Marchenko-Pastur")
    .replace(/_bl_ewma_denoised$/, " · BL + EWMA denoised")
    .replace(/_notrade2pct$/, " · no-trade τ=2%")
    .replace(/_notrade5pct$/, " · no-trade τ=5%")
    .replace(/_/g, " ");
}

/* 1 ─ Forest plot ΔSharpe vs 1/N con IC95 */
export function ForestPlot({
  filas, universe,
}: { filas: FilaAblacion[]; universe: string }) {
  const etapas = useMemo(() => {
    const all = [...new Set(filas.map((f) => f.etapa))];
    return all.filter((e) =>
      universe === "combined"
        ? e.includes("combined") || e === "v1_baseline"
        : e.includes("etf_clean"));
  }, [filas, universe]);
  const [etapaSel, setEtapaSel] = useState<string>("");
  const etapa = etapas.includes(etapaSel)
    ? etapaSel
    : etapas.find((e) => e.startsWith("fase5") && !e.includes("notrade")) ?? etapas[etapas.length - 1] ?? "";
  const rows = useMemo(() => {
    const inEtapa = filas.filter((f) => f.etapa === etapa);
    const ew = inEtapa.find((f) => f.estrategia === "equal_weight");
    if (!ew || !isNum(ew.sharpe)) return [];
    return inEtapa
      .filter((f) => f.estrategia !== "equal_weight" && isNum(f.sharpe))
      .map((f) => ({
        id: f.estrategia, label: etiqueta(f.estrategia),
        delta: (f.sharpe as number) - (ew.sharpe as number),
        lo: f.ic95_lo, hi: f.ic95_hi, sharpe: f.sharpe as number,
      }))
      .sort((a, b) => b.delta - a.delta);
  }, [filas, etapa]);
  const rowH = 30;
  const height = Math.max(150, rows.length * rowH + 56);
  const { ref, width } = useChartDimensions<HTMLDivElement>(height);
  const [tip, setTip] = useState<TooltipState | null>(null);
  const m = { l: width < 560 ? 118 : 176, r: 64, t: 12, b: 40 };
  const iw = Math.max(120, width - m.l - m.r);
  const dom = useMemo(() => {
    const vals = rows.flatMap((r) => [r.delta, r.lo ?? 0, r.hi ?? 0, 0]);
    const lo = Math.min(...vals, -0.1), hi = Math.max(...vals, 0.1);
    const pad = (hi - lo) * 0.06;
    return [lo - pad, hi + pad] as [number, number];
  }, [rows]);
  const x = scaleLinear().domain(dom).range([0, iw]);
  if (!rows.length) return <EmptyState>Sin filas de ablación para este universo en latest.json.</EmptyState>;
  const cruzan = rows.filter((r) => isNum(r.lo) && isNum(r.hi) && r.lo <= 0 && r.hi >= 0).length;
  return (
    <ChartFrame
      title="ΔSharpe fuera de muestra vs equal weight (1/N), con IC95"
      subtitle={`${cruzan} de ${rows.length} intervalos cruzan el cero en esta etapa: la ventaja sobre 1/N no es estadísticamente distinguible de cero.`}
      footnote="IC95 por block bootstrap pareado (fases 1–4) / bootstrap estacionario (fase 5) sobre retornos OOS diarios. Δ puntual = Sharpe de la estrategia − Sharpe 1/N de la misma etapa, misma descarga de datos."
      controls={
        <select
          className="search-input" value={etapa} aria-label="Etapa de ablación"
          onChange={(e) => setEtapaSel(e.target.value)} style={{ minWidth: 0 }}
        >
          {etapas.map((e) => <option key={e} value={e}>{etapaLabel(e)}</option>)}
        </select>
      }
    >
      <div className="chart-body" ref={ref}>
        <svg height={height} role="img" aria-label="Forest plot de ΔSharpe con intervalos de confianza">
          <g transform={`translate(${m.l},${m.t})`}>
            {x.ticks(6).map((v, i) => (
              <g key={i} transform={`translate(${x(v)},0)`}>
                <line y1={0} y2={rows.length * rowH} stroke={C.grid} />
                <text className="axis" y={rows.length * rowH + 18} textAnchor="middle"
                  style={{ fontFamily: "var(--font-mono)", fontSize: 10.5, fill: C.metadata }}>
                  {fmtSigned(v, 1)}
                </text>
              </g>
            ))}
            <line x1={x(0)} x2={x(0)} y1={-4} y2={rows.length * rowH + 4}
              stroke={C.benchmark} strokeWidth={1.4} strokeDasharray="5 4" />
            <text x={x(0)} y={-8} textAnchor="middle"
              style={{ fontSize: 11, fill: C.secondary, fontWeight: 600 }}>1/N = 0</text>
            {rows.map((r, i) => {
              const y = i * rowH + rowH / 2;
              const sig = isNum(r.lo) && isNum(r.hi) && (r.lo > 0 || r.hi < 0);
              const color = r.delta >= 0 ? C.positive : C.risk;
              return (
                <g key={r.id}
                  onPointerEnter={(e) => {
                    const rect = (e.currentTarget.ownerSVGElement as SVGSVGElement).getBoundingClientRect();
                    setTip({
                      x: e.clientX - rect.left, y: e.clientY - rect.top,
                      title: r.label,
                      rows: [
                        { label: "ΔSharpe vs 1/N", value: fmtSigned(r.delta, 3), color },
                        { label: "IC95", value: `[${fmtSigned(r.lo, 3)}, ${fmtSigned(r.hi, 3)}]` },
                        { label: "Sharpe OOS", value: fmtNum(r.sharpe, 3) },
                        { label: "Significativo", value: sig ? "sí" : "no (cruza 0)" },
                      ],
                    });
                  }}
                  onPointerLeave={() => setTip(null)}
                >
                  <rect x={-m.l} y={i * rowH} width={width} height={rowH} fill="transparent" />
                  <text x={-12} y={y + 4} textAnchor="end"
                    style={{ fontSize: 12.5, fill: C.ink, fontWeight: r.id === "perfil_moderado" ? 600 : 400 }}>
                    {r.label}
                  </text>
                  {isNum(r.lo) && isNum(r.hi) && (
                    <>
                      <line x1={x(r.lo)} x2={x(r.hi)} y1={y} y2={y} stroke={color} strokeWidth={2} opacity={0.55} />
                      <line x1={x(r.lo)} x2={x(r.lo)} y1={y - 5} y2={y + 5} stroke={color} strokeWidth={2} opacity={0.55} />
                      <line x1={x(r.hi)} x2={x(r.hi)} y1={y - 5} y2={y + 5} stroke={color} strokeWidth={2} opacity={0.55} />
                    </>
                  )}
                  <circle cx={x(r.delta)} cy={y} r={4.5} fill={color} stroke="#fff" strokeWidth={1.2} />
                  <text x={iw + 10} y={y + 4}
                    style={{ fontFamily: "var(--font-mono)", fontSize: 11.5, fill: C.secondary }}>
                    {fmtSigned(r.delta, 2)}
                  </text>
                </g>
              );
            })}
          </g>
        </svg>
        <ChartTooltip tip={tip} containerWidth={width} />
      </div>
    </ChartFrame>
  );
}

/* 2 ─ Turnover vs Sharpe (Voronoi) con conectores de adopción */
export function TurnoverScatter({
  filas, universe,
}: { filas: FilaAblacion[]; universe: string }) {
  const [yMode, setYMode] = useState<"sharpe" | "maxdd">("sharpe");
  const pts = useMemo(() => filas
    .filter((f) => (universe === "combined"
      ? f.etapa.includes("combined") || f.etapa === "v1_baseline"
      : f.etapa.includes("etf_clean"))
      && isNum(f.turnover_anual) && isNum(f.sharpe))
    .map((f) => ({
      id: `${f.etapa}:${f.estrategia}`, etapa: f.etapa, estrategia: f.estrategia,
      label: etiqueta(f.estrategia), x: f.turnover_anual as number,
      sharpe: f.sharpe as number, maxdd: f.max_dd,
    })), [filas, universe]);
  const height = 380;
  const { ref, width } = useChartDimensions<HTMLDivElement>(height);
  const [tip, setTip] = useState<TooltipState | null>(null);
  const [hover, setHover] = useState<string | null>(null);
  const svgRef = useRef<SVGSVGElement>(null);
  const m = { l: 52, r: 18, t: 16, b: 44 };
  const iw = Math.max(160, width - m.l - m.r), ih = height - m.t - m.b;
  const yVal = (p: typeof pts[number]) => yMode === "sharpe" ? p.sharpe : (p.maxdd ?? 0);
  const x = scaleLinear().domain([0, Math.max(0.2, ...pts.map((p) => p.x)) * 1.05]).range([0, iw]);
  const yDom = useMemo(() => {
    const vals = pts.map(yVal);
    const lo = Math.min(...vals), hi = Math.max(...vals), pad = (hi - lo) * 0.1 || 0.1;
    return [lo - pad, hi + pad] as [number, number];
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [pts, yMode]);
  const y = scaleLinear().domain(yDom).range([ih, 0]);
  const delaunay = useMemo(() => pts.length > 2
    ? Delaunay.from(pts.map((p) => [x(p.x), y(yVal(p))] as [number, number]))
    : null, [pts, x, y, yMode]); // eslint-disable-line react-hooks/exhaustive-deps
  const find = (id: string) => pts.find((p) => p.id === id);
  const connectors = [
    { from: find(`fase5_${universe}:perfil_moderado`), to: find(`fase5_${universe}_notrade5pct:perfil_moderado`), label: "no-trade τ=5% (adoptado)" },
    { from: find(`fase3_${universe}:perfil_moderado`), to: find(`fase3_${universe}:cvxpy_g02`), label: "cvxpy γ=0,02 (candidato)" },
  ].filter((c) => c.from && c.to) as { from: typeof pts[number]; to: typeof pts[number]; label: string }[];
  const pointer = usePointer(svgRef, (px, py) => {
    if (!delaunay) return;
    const i = delaunay.find(px - m.l, py - m.t);
    const p = pts[i];
    if (!p) return;
    setHover(p.id);
    setTip({
      x: px, y: py, title: `${p.label} · ${etapaLabel(p.etapa)}`,
      rows: [
        { label: "Turnover anual (una vía)", value: fmtNum(p.x, 3), color: strategyColor(p.estrategia) },
        { label: "Sharpe OOS", value: fmtNum(p.sharpe, 3) },
        { label: "Max drawdown", value: fmtPct(p.maxdd, 1) },
      ],
    });
  }, () => { setTip(null); setHover(null); });
  if (!pts.length) return <EmptyState>Sin filas de ablación para este universo.</EmptyState>;
  return (
    <ChartFrame
      title="Eficiencia operativa: turnover anual vs desempeño OOS"
      subtitle="Cada punto es una estrategia en una etapa de ablación. Abajo-izquierda rota poco; las flechas muestran el salto al adoptar no-trade τ=5% y el candidato cvxpy γ=0,02."
      footnote="Turnover anualizado UNA VÍA = media mensual de (1/2)Σ|Δw| × 12 (corrección Fase 0: los valores siempre fueron una vía, la mitad de Σ|Δw| anual; costos 5+5 bps sobre el nocional Σ|Δw|)."
      controls={
        <Segmented ariaLabel="Eje vertical" value={yMode} onChange={setYMode}
          options={[{ value: "sharpe", label: "Sharpe OOS" }, { value: "maxdd", label: "Max drawdown" }]} />
      }
    >
      <div className="chart-body" ref={ref}>
        <svg height={height} ref={svgRef} {...pointer} role="img"
          aria-label="Dispersión turnover contra Sharpe">
          <g transform={`translate(${m.l},${m.t})`}>
            <GridY scale={y} width={iw} formatTick={(v) => yMode === "sharpe" ? fmtNum(v, 1) : fmtPct(v, 0)} />
            {x.ticks(6).map((v, i) => (
              <text key={i} x={x(v)} y={ih + 18} textAnchor="middle"
                style={{ fontFamily: "var(--font-mono)", fontSize: 10.5, fill: C.metadata }}>
                {fmtNum(v, 1)}
              </text>
            ))}
            <line x1={0} x2={iw} y1={ih} y2={ih} stroke={C.hairline} />
            <text className="axis-label" x={iw} y={ih + 36} textAnchor="end">Turnover anual una vía (× capital / año)</text>
            {connectors.map((c, i) => (
              <g key={i}>
                <line x1={x(c.from.x)} y1={y(yVal(c.from))} x2={x(c.to.x)} y2={y(yVal(c.to))}
                  stroke={i === 0 ? C.positive : C.alert} strokeWidth={1.6} strokeDasharray="4 3" />
                <circle cx={x(c.to.x)} cy={y(yVal(c.to))} r={3.2} fill={i === 0 ? C.positive : C.alert} />
                <text x={(x(c.from.x) + x(c.to.x)) / 2} y={Math.min(y(yVal(c.from)), y(yVal(c.to))) - 9}
                  textAnchor="middle" style={{ fontSize: 11, fontWeight: 600, fill: i === 0 ? C.positive : C.alert }}>
                  {c.label}
                </text>
              </g>
            ))}
            {pts.map((p) => (
              <circle key={p.id} cx={x(p.x)} cy={y(yVal(p))}
                r={hover === p.id ? 6 : p.estrategia === "equal_weight" ? 5 : 3.6}
                fill={strategyColor(p.estrategia)}
                fillOpacity={hover && hover !== p.id ? 0.25 : 0.82}
                stroke="#fff" strokeWidth={1}
                style={{ transition: "r 150ms cubic-bezier(0.23,1,0.32,1), fill-opacity 150ms" }} />
            ))}
            {pts.filter((p) => p.estrategia === "equal_weight" && p.etapa.startsWith("fase5") && !p.etapa.includes("notrade"))
              .map((p) => (
                <text key={p.id} className="direct-label" x={x(p.x) + 9} y={y(yVal(p)) + 4} fill={C.benchmark}>
                  1/N
                </text>
              ))}
          </g>
        </svg>
        <ChartTooltip tip={tip} containerWidth={width} />
      </div>
    </ChartFrame>
  );
}

/* 3 ─ Dumbbell peso vs contribución al riesgo + exposición sector/clase */
export function RiskDumbbell({
  asignacion, perfiles, perfilId, mapaSectores, mapaClases, sectorCap, classCaps,
}: {
  asignacion: Asignacion[]; perfiles: Cartera[]; perfilId: string;
  mapaSectores?: Record<string, string>; mapaClases?: Record<string, string>;
  sectorCap?: number | null; classCaps?: Record<string, number | null> | null;
}) {
  const [sortBy, setSortBy] = useState<"peso" | "riesgo" | "brecha">("peso");
  const esModerado = perfilId === "perfil_moderado";
  const rows = useMemo(() => {
    if (esModerado) {
      return asignacion.filter((a) => isNum(a.peso) && (a.peso as number) > 0.001)
        .map((a) => ({ ticker: a.ticker, peso: a.peso as number, riesgo: a.contrib_riesgo }));
    }
    const perfil = perfiles.find((p) => p.id === perfilId);
    return (perfil?.pesos ?? []).map((p) => ({ ticker: p.ticker, peso: p.peso, riesgo: null as number | null }));
  }, [asignacion, perfiles, perfilId, esModerado]);
  const sorted = useMemo(() => [...rows].sort((a, b) => {
    if (sortBy === "riesgo") return (b.riesgo ?? -1) - (a.riesgo ?? -1);
    if (sortBy === "brecha") return ((b.riesgo ?? 0) - b.peso) - ((a.riesgo ?? 0) - a.peso);
    return b.peso - a.peso;
  }).slice(0, 18), [rows, sortBy]);
  const rowH = 26;
  const height = sorted.length * rowH + 52;
  const { ref, width } = useChartDimensions<HTMLDivElement>(height);
  const [tip, setTip] = useState<TooltipState | null>(null);
  const m = { l: 64, r: 20, t: 10, b: 40 };
  const iw = Math.max(140, width - m.l - m.r);
  const maxV = Math.max(0.05, ...sorted.flatMap((r) => [r.peso, r.riesgo ?? 0])) * 1.12;
  const x = scaleLinear().domain([0, maxV]).range([0, iw]);

  const exposicion = useMemo(() => {
    const perfil = perfiles.find((p) => p.id === perfilId);
    const pesos = perfil?.pesos ?? [];
    const porSector = new Map<string, number>();
    const porClase = new Map<string, number>();
    for (const p of pesos) {
      const sec = mapaSectores?.[p.ticker];
      if (sec) porSector.set(sec, (porSector.get(sec) ?? 0) + p.peso);
      const clase = mapaClases?.[p.ticker] ?? "sin_clase";
      porClase.set(clase, (porClase.get(clase) ?? 0) + p.peso);
    }
    return {
      sectores: [...porSector.entries()].sort((a, b) => b[1] - a[1]),
      clases: [...porClase.entries()].sort((a, b) => b[1] - a[1]),
    };
  }, [perfiles, perfilId, mapaSectores, mapaClases]);

  if (!rows.length) return <EmptyState>Sin asignación exportada para este perfil/universo.</EmptyState>;
  return (
    <>
      <ChartFrame
        title={`Peso de capital vs contribución al riesgo — ${etiqueta(perfilId)}`}
        subtitle={esModerado
          ? "Donde el punto carmesí supera al azul, el activo aporta más riesgo del que pesa; SHY pesa mucho y arriesga casi nada."
          : "La contribución al riesgo solo está calculada en el pipeline para el perfil moderado; aquí se muestran los pesos, sin inventar la otra serie."}
        footnote="Contribución al riesgo = w_i(Σw)_i / (wᵀΣw), normalizada a 100%. Top 18 posiciones por el criterio elegido."
        controls={
          <Segmented ariaLabel="Ordenar por" value={sortBy} onChange={setSortBy}
            options={[
              { value: "peso", label: "Peso" }, { value: "riesgo", label: "Riesgo" },
              { value: "brecha", label: "Brecha" },
            ]} />
        }
        legend={<Legend items={[
          { id: "peso", label: "Peso de capital", color: C.accent },
          ...(esModerado ? [{ id: "riesgo", label: "Contribución al riesgo", color: C.risk }] : []),
        ]} />}
      >
        <div className="chart-body" ref={ref}>
          <svg height={height} role="img" aria-label="Dumbbell peso contra contribución al riesgo">
            <g transform={`translate(${m.l},${m.t})`}>
              {x.ticks(5).map((v, i) => (
                <g key={i} transform={`translate(${x(v)},0)`}>
                  <line y1={0} y2={sorted.length * rowH} stroke={C.grid} />
                  <text y={sorted.length * rowH + 18} textAnchor="middle"
                    style={{ fontFamily: "var(--font-mono)", fontSize: 10.5, fill: C.metadata }}>
                    {fmtPct(v, 0)}
                  </text>
                </g>
              ))}
              {sorted.map((r, i) => {
                const y = i * rowH + rowH / 2;
                return (
                  <g key={r.ticker}
                    onPointerEnter={(e) => {
                      const rect = (e.currentTarget.ownerSVGElement as SVGSVGElement).getBoundingClientRect();
                      setTip({
                        x: e.clientX - rect.left, y: e.clientY - rect.top, title: r.ticker,
                        rows: [
                          { label: "Peso de capital", value: fmtPct(r.peso, 2), color: C.accent },
                          ...(isNum(r.riesgo)
                            ? [{ label: "Contribución al riesgo", value: fmtPct(r.riesgo, 2), color: C.risk },
                               { label: "Brecha riesgo − peso", value: fmtPct((r.riesgo as number) - r.peso, 2) }]
                            : [{ label: "Contribución al riesgo", value: "solo moderado" }]),
                        ],
                      });
                    }}
                    onPointerLeave={() => setTip(null)}
                  >
                    <rect x={-m.l} y={i * rowH} width={width} height={rowH} fill="transparent" />
                    <text x={-10} y={y + 4} textAnchor="end"
                      style={{ fontFamily: "var(--font-mono)", fontSize: 12, fill: C.ink }}>{r.ticker}</text>
                    {isNum(r.riesgo) && (
                      <line x1={x(r.peso)} x2={x(r.riesgo)} y1={y} y2={y} stroke={C.metadata} strokeWidth={1.4} opacity={0.6} />
                    )}
                    <circle cx={x(r.peso)} cy={y} r={4.6} fill={C.accent} stroke="#fff" strokeWidth={1.2} />
                    {isNum(r.riesgo) && (
                      <circle cx={x(r.riesgo)} cy={y} r={4.6} fill={C.risk} stroke="#fff" strokeWidth={1.2} />
                    )}
                  </g>
                );
              })}
            </g>
          </svg>
          <ChartTooltip tip={tip} containerWidth={width} />
        </div>
      </ChartFrame>
      <ExposureBars
        titulo="Exposición consolidada por sector (ETF sectorial + acciones del sector)"
        items={exposicion.sectores} cap={sectorCap ?? 0.4}
        capLabel={`tope sectorial ${fmtPct(sectorCap ?? 0.4, 0)}`}
        nota="El tope sectorial consolidado (fase 1) agrupa el ETF sectorial con las acciones del mismo sector: cierra la fuga de doble exposición tipo XOM + CVX + XLE."
      />
      <ExposureBars
        titulo="Exposición por clase de activo"
        items={exposicion.clases.map(([k, v]) => [etiqueta(k), v] as [string, number])}
        cap={null}
        capLabel={classCaps
          ? `topes por clase: ${Object.entries(classCaps).map(([k, v]) => `${etiqueta(k)} ${fmtPct(v, 0)}`).join(" · ")}`
          : undefined}
        nota="Los topes por clase son límites de cordura holgados (equity 95%, bonos 80%, largos 50%, oro/commodities 40%), no parámetros ajustados para ganarle a 1/N."
      />
    </>
  );
}

function ExposureBars({
  titulo, items, cap, capLabel, nota,
}: {
  titulo: string; items: [string, number][]; cap: number | null;
  capLabel?: string; nota: string;
}) {
  const height = items.length * 24 + 46;
  const { ref, width } = useChartDimensions<HTMLDivElement>(height);
  const m = { l: width < 560 ? 108 : 150, r: 56, t: 8, b: 34 };
  const iw = Math.max(120, width - m.l - m.r);
  const maxV = Math.max(cap ?? 0, ...items.map((i) => i[1]), 0.1) * 1.08;
  const x = scaleLinear().domain([0, maxV]).range([0, iw]);
  if (!items.length) return null;
  return (
    <ChartFrame title={titulo} footnote={nota}>
      <div className="chart-body" ref={ref}>
        <svg height={height} role="img" aria-label={titulo}>
          <g transform={`translate(${m.l},${m.t})`}>
            {items.map(([label, v], i) => {
              const y = i * 24;
              const over = cap != null && v > cap + 1e-9;
              return (
                <g key={label}>
                  <text x={-10} y={y + 13} textAnchor="end" style={{ fontSize: 12, fill: C.secondary }}>{label}</text>
                  <rect x={0} y={y + 3} width={Math.max(1, x(v))} height={13} rx={2}
                    fill={over ? C.risk : C.accent} opacity={0.85} />
                  <text x={x(v) + 7} y={y + 14}
                    style={{ fontFamily: "var(--font-mono)", fontSize: 11.5, fill: over ? C.risk : C.secondary }}>
                    {fmtPct(v, 1)}
                  </text>
                </g>
              );
            })}
            {cap != null && (
              <g>
                <line x1={x(cap)} x2={x(cap)} y1={0} y2={items.length * 24}
                  stroke={C.risk} strokeWidth={1.4} strokeDasharray="5 4" />
                <text x={x(cap)} y={items.length * 24 + 18} textAnchor="middle"
                  style={{ fontSize: 11, fill: C.risk, fontWeight: 600 }}>{capLabel}</text>
              </g>
            )}
            {cap == null && capLabel && (
              <text x={0} y={items.length * 24 + 20} style={{ fontSize: 11.5, fill: C.metadata }}>{capLabel}</text>
            )}
          </g>
        </svg>
      </div>
    </ChartFrame>
  );
}

/* 4 ─ Frontera riesgo-retorno: esperado hoy vs realizado OOS */
export function FrontierScatter({
  perfiles, optimizadores, motores, backtest, rf,
}: {
  perfiles: Cartera[]; optimizadores: Cartera[]; motores: Cartera[];
  backtest: BacktestRow[]; rf: number | null | undefined;
}) {
  const [mode, setMode] = useState<"insample" | "oos">("oos");
  const height = 400;
  const { ref, width } = useChartDimensions<HTMLDivElement>(height);
  const [tip, setTip] = useState<TooltipState | null>(null);
  const [hover, setHover] = useState<string | null>(null);
  const svgRef = useRef<SVGSVGElement>(null);
  const m = { l: 56, r: 18, t: 16, b: 46 };
  const iw = Math.max(180, width - m.l - m.r), ih = height - m.t - m.b;

  const points = useMemo(() => {
    const inSample = [
      ...perfiles.map((p) => ({ id: p.id, kind: "perfil" as const, vol: p.vol_anual, ret: p.ret_esperado_anual, sharpe: p.sharpe_esperado })),
      ...optimizadores.map((p) => ({ id: p.id, kind: "optimizador" as const, vol: p.vol_anual, ret: p.ret_esperado_anual, sharpe: p.sharpe_esperado })),
      ...motores.map((p) => ({ id: p.id, kind: "motor" as const, vol: p.vol_anual, ret: p.ret_esperado_anual, sharpe: p.sharpe_esperado })),
    ];
    const oosById = new Map(backtest.map((b) => [b.estrategia, b]));
    return inSample
      .filter((p) => isNum(p.vol) && isNum(p.ret))
      .map((p) => {
        const oos = oosById.get(p.id);
        return {
          ...p, label: etiqueta(p.id),
          inVol: p.vol as number, inRet: p.ret as number,
          oosVol: oos && isNum(oos.vol) ? oos.vol : null,
          oosRet: oos && isNum(oos.cagr) ? oos.cagr : null,
          oosSharpe: oos?.sharpe ?? null,
          turnover: oos?.turnover_anual ?? null,
        };
      });
  }, [perfiles, optimizadores, motores, backtest]);

  const visible = points.filter((p) => mode === "insample" || (p.oosVol != null && p.oosRet != null));
  const allX = points.flatMap((p) => [p.inVol, p.oosVol ?? p.inVol]);
  const allY = points.flatMap((p) => [p.inRet, p.oosRet ?? p.inRet]);
  const x = scaleLinear().domain([0, Math.max(...allX, 0.1) * 1.08]).range([0, iw]);
  const yLo = Math.min(0, ...allY), yHi = Math.max(...allY, 0.1) * 1.1;
  const y = scaleLinear().domain([yLo, yHi]).range([ih, 0]);
  const pos = (p: typeof points[number]) => mode === "insample"
    ? { cx: x(p.inVol), cy: y(p.inRet) }
    : { cx: x(p.oosVol as number), cy: y(p.oosRet as number) };
  const delaunay = useMemo(() => visible.length > 2
    ? Delaunay.from(visible.map((p) => { const q = pos(p); return [q.cx, q.cy] as [number, number]; }))
    : null, [visible, mode, width]); // eslint-disable-line react-hooks/exhaustive-deps
  const pointer = usePointer(svgRef, (px, py) => {
    if (!delaunay) return;
    const p = visible[delaunay.find(px - m.l, py - m.t)];
    if (!p) return;
    setHover(p.id);
    setTip({
      x: px, y: py, title: p.label,
      rows: [
        { label: "Esperado hoy (μ, Σ)", value: `${fmtPct(p.inRet, 1)} · vol ${fmtPct(p.inVol, 1)}`, color: strategyColor(p.id) },
        ...(p.oosRet != null
          ? [{ label: "Realizado OOS (CAGR, vol)", value: `${fmtPct(p.oosRet, 1)} · vol ${fmtPct(p.oosVol, 1)}` },
             { label: "Sharpe OOS", value: fmtNum(p.oosSharpe, 3) },
             { label: "Turnover anual", value: fmtNum(p.turnover, 3) }]
          : [{ label: "OOS", value: "sin fila walk-forward (solo in-sample)" }]),
      ],
    });
  }, () => { setTip(null); setHover(null); });

  const isoSharpes = [0.25, 0.5, 0.75, 1.0];
  return (
    <ChartFrame
      title="Frontera riesgo–retorno: lo que el modelo espera vs lo que ocurrió"
      subtitle={mode === "oos"
        ? "Walk-forward fuera de muestra: máximo Sharpe promete la mejor esquina y entrega una de las peores; 1/N queda arriba a la derecha."
        : "In-sample con μ y Σ de hoy: así de optimista se ve el modelo antes de enfrentarse al futuro."}
      footnote={`Curvas iso-Sharpe con rf ^IRX = ${fmtPct(rf, 2)}. ◆ perfiles por utilidad, ● optimizadores/motores. Los motores cvxpy/NCO/régimen no tienen fila OOS con el mismo id: en modo OOS desaparecen y quedan etiquetados en el tooltip in-sample.`}
      controls={
        <Segmented ariaLabel="Modo frontera" value={mode} onChange={setMode}
          options={[
            { value: "insample", label: "In-sample esperado" },
            { value: "oos", label: "Walk-forward OOS" },
          ]} />
      }
    >
      <div className="chart-body" ref={ref}>
        <svg height={height} ref={svgRef} {...pointer} role="img" aria-label="Frontera riesgo retorno">
          <g transform={`translate(${m.l},${m.t})`}>
            <GridY scale={y} width={iw} formatTick={(v) => fmtPct(v, 0)} />
            {isNum(rf) && isoSharpes.map((s) => {
              const x2 = x.domain()[1];
              return (
                <g key={s}>
                  <line x1={x(0)} y1={y(rf)} x2={x(x2)} y2={y(rf + s * x2)}
                    stroke={C.metadata} strokeWidth={0.8} opacity={0.35} strokeDasharray="2 4" />
                  <text x={x(x2) - 4} y={y(rf + s * x2) - 4} textAnchor="end"
                    style={{ fontSize: 10, fill: C.metadata }}>Sharpe {s.toFixed(2)}</text>
                </g>
              );
            })}
            {x.ticks(6).map((v, i) => (
              <text key={i} x={x(v)} y={ih + 18} textAnchor="middle"
                style={{ fontFamily: "var(--font-mono)", fontSize: 10.5, fill: C.metadata }}>{fmtPct(v, 0)}</text>
            ))}
            <line x1={0} x2={iw} y1={ih} y2={ih} stroke={C.hairline} />
            <text className="axis-label" x={iw} y={ih + 36} textAnchor="end">Volatilidad anual</text>
            <text className="axis-label" x={-40} y={-4}>{mode === "oos" ? "CAGR OOS" : "Retorno esperado μ"}</text>
            {visible.map((p) => {
              const q = pos(p);
              const color = strategyColor(p.id);
              const r = hover === p.id ? 7 : 5;
              const common = {
                fill: color, fillOpacity: hover && hover !== p.id ? 0.25 : 0.9,
                stroke: "#fff", strokeWidth: 1.2,
                style: { transition: "cx 240ms cubic-bezier(0.23,1,0.32,1), cy 240ms cubic-bezier(0.23,1,0.32,1), fill-opacity 150ms" },
              } as const;
              return p.kind === "perfil" ? (
                <rect key={p.id} x={q.cx - r} y={q.cy - r} width={r * 2} height={r * 2}
                  transform={`rotate(45 ${q.cx} ${q.cy})`} {...common}
                  style={{ transition: "x 240ms cubic-bezier(0.23,1,0.32,1), y 240ms cubic-bezier(0.23,1,0.32,1), fill-opacity 150ms" }} />
              ) : (
                <circle key={p.id} cx={q.cx} cy={q.cy} r={r} {...common} />
              );
            })}
            {visible
              .filter((p) => ["equal_weight", "perfil_moderado", "max_sharpe"].includes(p.id))
              .map((p) => {
                const q = pos(p);
                return (
                  <text key={`l-${p.id}`} className="direct-label" x={q.cx + 10} y={q.cy + 4}
                    fill={strategyColor(p.id)}
                    style={{ transition: "x 240ms cubic-bezier(0.23,1,0.32,1), y 240ms cubic-bezier(0.23,1,0.32,1)" }}>
                    {p.id === "equal_weight" ? "1/N" : p.label}
                  </text>
                );
              })}
          </g>
        </svg>
        <ChartTooltip tip={tip} containerWidth={width} />
      </div>
    </ChartFrame>
  );
}
