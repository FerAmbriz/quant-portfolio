"use client";
import { useMemo, useRef, useState } from "react";
import type { BacktestRow } from "../../lib/data";
import { etiqueta } from "../../lib/data";
import { Segmented } from "../ui";
import {
  C, ChartFrame, ChartTooltip, EmptyState, GridY, Legend, SERIES_PALETTE,
  area, bisector, fmtDate, fmtNum, fmtPct, fmtSigned, isNum, line, parseDate,
  scaleLinear, scaleTime, stack, strategyColor, useChartDimensions,
  usePointer, type TooltipState,
} from "./infra";

type Row = Record<string, number | string | null>;

/* 8a ─ Pesos OOS apilados */
export function WeightsStack({
  pesosOos,
}: {
  pesosOos: Record<string, { fechas: string[]; series: Record<string, (number | null)[]> }> | null | undefined;
}) {
  const strategies = pesosOos ? Object.keys(pesosOos) : [];
  const [strategy, setStrategy] = useState("perfil_moderado");
  const height = 360;
  const { ref, width } = useChartDimensions<HTMLDivElement>(height);
  const [tip, setTip] = useState<TooltipState | null>(null);
  const [hoverDate, setHoverDate] = useState<Date | null>(null);
  const svgRef = useRef<SVGSVGElement>(null);
  const m = { l: 48, r: 16, t: 14, b: 42 };
  const iw = Math.max(180, width - m.l - m.r), ih = height - m.t - m.b;
  const active = pesosOos?.[strategy] ?? (strategies.length ? pesosOos?.[strategies[0]] : undefined);
  const model = useMemo(() => {
    if (!active) return null;
    const keys = Object.keys(active.series);
    const dates = active.fechas.map(parseDate);
    const data = active.fechas.map((_, i) => {
      const row: Record<string, number> = {};
      for (const k of keys) row[k] = active.series[k][i] ?? 0;
      return row;
    });
    const layers = stack<Record<string, number>>().keys(keys)(data);
    return { keys, dates, layers, data };
  }, [active]);
  const x = scaleTime()
    .domain(model ? [model.dates[0], model.dates[model.dates.length - 1]] : [new Date(), new Date()])
    .range([0, iw]);
  const y = scaleLinear().domain([0, 1]).range([ih, 0]);
  const bisectDate = useMemo(() => bisector<Date, Date>((d) => d).center, []);
  const pointer = usePointer(svgRef, (px, py) => {
    if (!model) return;
    const i = Math.max(0, Math.min(model.dates.length - 1, bisectDate(model.dates, x.invert(px - m.l))));
    setHoverDate(model.dates[i]);
    const rows = model.keys
      .map((k, ki) => ({ label: k, value: fmtPct(model.data[i][k], 1), color: SERIES_PALETTE[ki % SERIES_PALETTE.length], v: model.data[i][k] }))
      .filter((r) => r.v > 0.005).sort((a, b) => b.v - a.v)
      .map(({ v, ...r }) => r);
    setTip({ x: px, y: py, title: `${etiqueta(strategy)} · ${active?.fechas[i] ?? ""}`, rows });
  }, () => { setTip(null); setHoverDate(null); });
  if (!model || !active) return <EmptyState>Sin pesos OOS exportados para este universo.</EmptyState>;
  const areaGen = area<[number, number] & { data: Record<string, number> }>()
    .x((_, i) => x(model.dates[i])).y0((d) => y(d[0])).y1((d) => y(d[1]));
  return (
    <ChartFrame
      title="Estabilidad de pesos fuera de muestra (rebalanceo mensual)"
      subtitle="Máximo Sharpe persigue el ruido mes a mes; 1/N y HRP casi no se mueven. El churn se paga en costos."
      footnote="Top 12 activos por peso medio OOS + «Otros», agrupado en el exportador desde weights_oos/. Pesos objetivo en cada rebalanceo mensual walk-forward."
      controls={
        <select className="search-input" value={strategy} aria-label="Estrategia pesos OOS"
          onChange={(e) => setStrategy(e.target.value)} style={{ minWidth: 0 }}>
          {strategies.map((s) => <option key={s} value={s}>{etiqueta(s)}</option>)}
        </select>
      }
      legend={<Legend items={model.keys.map((k, i) => ({
        id: k, label: k, color: SERIES_PALETTE[i % SERIES_PALETTE.length],
      }))} />}
    >
      <div className="chart-body" ref={ref}>
        <svg height={height} ref={svgRef} {...pointer} role="img" aria-label="Pesos OOS apilados">
          <g transform={`translate(${m.l},${m.t})`}>
            {model.layers.map((layer, i) => (
              <path key={layer.key} d={areaGen(layer as never) ?? undefined}
                fill={SERIES_PALETTE[i % SERIES_PALETTE.length]} opacity={0.82}
                stroke="#faf9f6" strokeWidth={0.4} />
            ))}
            <GridY scale={y} width={iw} ticks={4} formatTick={(v) => fmtPct(v, 0)} />
            {x.ticks(6).map((d, i) => (
              <text key={i} x={x(d)} y={ih + 18} textAnchor="middle"
                style={{ fontFamily: "var(--font-mono)", fontSize: 10.5, fill: C.metadata }}>{fmtDate(d)}</text>
            ))}
            {hoverDate && (
              <line x1={x(hoverDate)} x2={x(hoverDate)} y1={0} y2={ih}
                stroke={C.metadata} strokeDasharray="3 3" />
            )}
          </g>
        </svg>
        <ChartTooltip tip={tip} containerWidth={width} />
      </div>
    </ChartFrame>
  );
}

/* 8b ─ Turnover / DSR / breakeven */
export function TurnoverDsrBreakeven({
  backtest, dsr, breakeven,
}: {
  backtest: BacktestRow[]; dsr: Row[];
  breakeven: Record<string, Row> | undefined;
}) {
  const [mode, setMode] = useState<"turnover" | "dsr" | "breakeven">("turnover");
  const rows = useMemo(() => {
    const dsrById = new Map(dsr.map((d) => [String(d.estrategia), d]));
    return backtest.map((b) => ({
      id: b.estrategia, label: etiqueta(b.estrategia),
      turnover: b.turnover_anual ?? null,
      dsr: isNum(dsrById.get(b.estrategia)?.dsr) ? (dsrById.get(b.estrategia)?.dsr as number) : null,
      be: breakeven?.[b.estrategia] ?? null,
    }));
  }, [backtest, dsr, breakeven]);
  const sorted = [...rows].sort((a, b) => {
    const va = mode === "turnover" ? a.turnover : mode === "dsr" ? a.dsr
      : isNum(a.be?.breakeven_bps_vs_ew) ? (a.be?.breakeven_bps_vs_ew as number) : null;
    const vb = mode === "turnover" ? b.turnover : mode === "dsr" ? b.dsr
      : isNum(b.be?.breakeven_bps_vs_ew) ? (b.be?.breakeven_bps_vs_ew as number) : null;
    if (va == null) return 1; if (vb == null) return -1;
    return vb - va;
  });
  const rowH = 30;
  const height = sorted.length * rowH + 64;
  const { ref, width } = useChartDimensions<HTMLDivElement>(height);
  const m = { l: width < 560 ? 118 : 176, r: 150, t: 12, b: 44 };
  const iw = Math.max(130, width - m.l - m.r);
  const valueOf = (r: typeof rows[number]) => mode === "turnover" ? r.turnover
    : mode === "dsr" ? r.dsr
    : isNum(r.be?.breakeven_bps_vs_ew) ? (r.be?.breakeven_bps_vs_ew as number) : null;
  const vals = sorted.map(valueOf).filter(isNum);
  const dom: [number, number] = mode === "dsr"
    ? [0, 1.05]
    : [Math.min(0, ...vals) * 1.15, Math.max(0.1, ...vals) * 1.15];
  const x = scaleLinear().domain(dom).range([0, iw]);
  const nTrials = dsr.find((d) => isNum(d.n_trials))?.n_trials;
  const subtitles = {
    turnover: "Rotación anualizada UNA VÍA ((1/2)Σ|Δw| mensual × 12) tras no-trade τ=5%: el moderado bajó de 1,12 a ~0,52 en combined sin perder Sharpe.",
    dsr: `Deflated Sharpe Ratio penalizando ${isNum(nTrials) ? Math.round(nTrials) : 35} ensayos del registro de experimentos (antes N=35 de memoria: subestimaba la selección), asimetría y curtosis. Sobre 0,95 sería evidencia fuerte; con el conteo honesto nadie llega.`,
    breakeven: "Costo por operación al que cada estrategia empataría a 1/N en Sharpe. Negativo = ya pierde a costo cero; sin raíz = ni subsidiada empata.",
  } as const;
  return (
    <ChartFrame
      title="Costo operativo y evidencia ajustada por selección"
      subtitle={subtitles[mode]}
      footnote="Turnover una vía (1/2)Σ|Δw| anualizado. Breakeven calculado contra 1/N; donde no hay raíz en [−200, 200] bps se anota el texto, no una barra en cero. DSR honesto desde el registro (Fase 0); el legacy N=35 va en la tabla de validación."
      controls={
        <Segmented ariaLabel="Métrica operativa" value={mode} onChange={setMode}
          options={[
            { value: "turnover", label: "Turnover" },
            { value: "dsr", label: "DSR" },
            { value: "breakeven", label: "Breakeven bps" },
          ]} />
      }
    >
      <div className="chart-body" ref={ref}>
        <svg height={height} role="img" aria-label="Turnover DSR breakeven">
          <g transform={`translate(${m.l},${m.t})`}>
            {x.ticks(5).map((v, i) => (
              <g key={i} transform={`translate(${x(v)},0)`}>
                <line y1={0} y2={sorted.length * rowH} stroke={C.grid} />
                <text y={sorted.length * rowH + 18} textAnchor="middle"
                  style={{ fontFamily: "var(--font-mono)", fontSize: 10.5, fill: C.metadata }}>
                  {mode === "breakeven" ? fmtNum(v, 0) : fmtNum(v, 2)}
                </text>
              </g>
            ))}
            {mode === "dsr" && (
              <g>
                <line x1={x(0.95)} x2={x(0.95)} y1={0} y2={sorted.length * rowH}
                  stroke={C.positive} strokeWidth={1.4} strokeDasharray="5 4" />
                <text x={x(0.95)} y={sorted.length * rowH + 34} textAnchor="middle"
                  style={{ fontSize: 11, fontWeight: 600, fill: C.positive }}>DSR 0,95</text>
              </g>
            )}
            {mode === "breakeven" && (
              <line x1={x(0)} x2={x(0)} y1={0} y2={sorted.length * rowH} stroke={C.hairline} strokeWidth={1.4} />
            )}
            {sorted.map((r, i) => {
              const v = valueOf(r);
              const y = i * rowH + 6;
              const color = strategyColor(r.id);
              return (
                <g key={r.id}>
                  <text x={-10} y={y + 13} textAnchor="end"
                    style={{ fontSize: 12.5, fill: C.ink, fontWeight: r.id === "equal_weight" ? 600 : 400 }}>
                    {r.id === "equal_weight" ? "1/N" : r.label}
                  </text>
                  {isNum(v) ? (
                    <>
                      <rect x={Math.min(x(0), x(v))} y={y} width={Math.max(1, Math.abs(x(v) - x(0)))}
                        height={16} rx={2} fill={mode === "breakeven" && v < 0 ? C.risk : color} opacity={0.88} />
                      <text x={x(v) + (v < 0 ? -7 : 7)} y={y + 13} textAnchor={v < 0 ? "end" : "start"}
                        style={{ fontFamily: "var(--font-mono)", fontSize: 11.5, fill: C.secondary }}>
                        {mode === "breakeven" ? `${fmtNum(v, 0)} bps` : fmtNum(v, 3)}
                      </text>
                    </>
                  ) : (
                    <text x={8} y={y + 13} style={{ fontSize: 11.5, fill: C.metadata, fontStyle: "italic" }}>
                      {mode === "breakeven"
                        ? String(r.be?.nota ?? "sin raíz en [−200, 200] bps")
                        : "—"}
                    </text>
                  )}
                </g>
              );
            })}
          </g>
        </svg>
      </div>
    </ChartFrame>
  );
}

/* 9 ─ IC cross-sectional mensual del ranking */
export function RankingIc({
  serie, resumen,
}: {
  serie: { fechas: string[]; ic: (number | null)[] } | null | undefined;
  resumen: Record<string, number | string | null> | null | undefined;
}) {
  const height = 330;
  const { ref, width } = useChartDimensions<HTMLDivElement>(height);
  const [tip, setTip] = useState<TooltipState | null>(null);
  const [hover, setHover] = useState<number | null>(null);
  const svgRef = useRef<SVGSVGElement>(null);
  const m = { l: 48, r: 16, t: 16, b: 44 };
  const iw = Math.max(180, width - m.l - m.r), ih = height - m.t - m.b;
  const model = useMemo(() => {
    if (!serie || !serie.fechas.length) return null;
    const dates = serie.fechas.map(parseDate);
    const ic = serie.ic;
    const ma12 = ic.map((_, i) => {
      const win = ic.slice(Math.max(0, i - 11), i + 1).filter(isNum);
      return win.length >= 6 ? win.reduce((a, b) => a + b, 0) / win.length : null;
    });
    let acc = 0;
    const cumulative = ic.map((v) => { acc += v ?? 0; return acc; });
    return { dates, ic, ma12, cumulative };
  }, [serie]);
  const x = scaleTime()
    .domain(model ? [model.dates[0], model.dates[model.dates.length - 1]] : [new Date(), new Date()])
    .range([0, iw]);
  const vals = model?.ic.filter(isNum) ?? [0.1];
  const yMax = Math.max(0.2, ...vals.map(Math.abs)) * 1.1;
  const y = scaleLinear().domain([-yMax, yMax]).range([ih, 0]);
  const barW = model ? Math.max(1.5, iw / model.dates.length - 1) : 3;
  const bisectDate = useMemo(() => bisector<Date, Date>((d) => d).center, []);
  const pointer = usePointer(svgRef, (px, py) => {
    if (!model) return;
    const i = Math.max(0, Math.min(model.dates.length - 1, bisectDate(model.dates, x.invert(px - m.l))));
    setHover(i);
    setTip({
      x: px, y: py, title: serie?.fechas[i] ?? "",
      rows: [
        { label: "IC Spearman mensual", value: fmtSigned(model.ic[i], 3), color: (model.ic[i] ?? 0) >= 0 ? C.positive : C.risk },
        { label: "Media móvil 12m", value: fmtSigned(model.ma12[i], 3) },
        { label: "IC acumulado", value: fmtSigned(model.cumulative[i], 2) },
      ],
    });
  }, () => { setTip(null); setHover(null); });
  if (!model) return <EmptyState>Sin serie de IC del ranking exportada para este universo.</EmptyState>;
  const maPath = line<{ d: Date; v: number | null }>()
    .defined((p) => p.v != null).x((p) => x(p.d)).y((p) => y(p.v as number))(
      model.dates.map((d, i) => ({ d, v: model.ma12[i] }))) ?? undefined;
  const tStat = resumen?.t_stat, icir = resumen?.icir_anualizado, icMedia = resumen?.ic_media;
  return (
    <ChartFrame
      title="IC cross-sectional mensual del ranking (Spearman, fuera de muestra)"
      subtitle={`IC medio ${fmtSigned(isNum(icMedia) ? icMedia : null, 3)}, ICIR anualizado ${fmtSigned(isNum(icir) ? icir : null, 2)}, t = ${fmtSigned(isNum(tStat) ? tStat : null, 2)}: el ranking ordena el pasado, no predice el futuro. Es diagnóstico, no señal de alfa.`}
      footnote="Cada barra: correlación de rangos entre el score del ranking y el retorno del mes siguiente, calculada solo con información previa. Línea: media móvil de 12 meses."
      legend={<Legend items={[
        { id: "pos", label: "IC > 0", color: C.positive },
        { id: "neg", label: "IC < 0", color: C.risk },
        { id: "ma", label: "Media móvil 12m", color: C.benchmark },
      ]} />}
    >
      <div className="chart-body" ref={ref}>
        <svg height={height} ref={svgRef} {...pointer} role="img" aria-label="IC mensual del ranking">
          <g transform={`translate(${m.l},${m.t})`}>
            <GridY scale={y} width={iw} ticks={5} formatTick={(v) => fmtSigned(v, 1)} />
            {model.ic.map((v, i) => isNum(v) && (
              <rect key={i} x={x(model.dates[i]) - barW / 2} width={barW}
                y={Math.min(y(0), y(v))} height={Math.max(1, Math.abs(y(v) - y(0)))}
                fill={v >= 0 ? C.positive : C.risk}
                opacity={hover == null || hover === i ? 0.78 : 0.3} />
            ))}
            <path d={maPath} fill="none" stroke={C.benchmark} strokeWidth={1.8} />
            <line x1={0} x2={iw} y1={y(0)} y2={y(0)} stroke={C.hairline} strokeWidth={1.4} />
            {x.ticks(6).map((d, i) => (
              <text key={i} x={x(d)} y={ih + 18} textAnchor="middle"
                style={{ fontFamily: "var(--font-mono)", fontSize: 10.5, fill: C.metadata }}>{fmtDate(d)}</text>
            ))}
            {hover != null && (
              <line x1={x(model.dates[hover])} x2={x(model.dates[hover])} y1={0} y2={ih}
                stroke={C.metadata} strokeDasharray="3 3" />
            )}
          </g>
        </svg>
        <ChartTooltip tip={tip} containerWidth={width} />
      </div>
    </ChartFrame>
  );
}

/* 10 ─ Régimen HMM: probabilidades filtradas + SPY + subseñales de estrés */
export function RegimePanel({
  historia, subsenales,
}: {
  historia: {
    fechas: string[]; score: (number | null)[];
    p_calma: (number | null)[]; p_transicion: (number | null)[];
    p_estres: (number | null)[]; spy: (number | null)[];
  };
  subsenales: { fechas: string[]; series: Record<string, (number | null)[]> };
}) {
  const [subsignal, setSubsignal] = useState("vix_nivel");
  const height = 500;
  const { ref, width } = useChartDimensions<HTMLDivElement>(height);
  const [tip, setTip] = useState<TooltipState | null>(null);
  const [hover, setHover] = useState<number | null>(null);
  const svgRef = useRef<SVGSVGElement>(null);
  const m = { l: 48, r: 16, t: 14, b: 42 };
  const iw = Math.max(180, width - m.l - m.r);
  const probsH = 150, spyH = 150, subH = 96, gap = 30;
  const model = useMemo(() => {
    const dates = historia.fechas.map(parseDate);
    const rows = historia.fechas.map((_, i) => ({
      calma: historia.p_calma[i] ?? 0,
      transicion: historia.p_transicion[i] ?? 0,
      estres: historia.p_estres[i] ?? 0,
    }));
    const layers = stack<Record<string, number>>()
      .keys(["calma", "transicion", "estres"])(rows);
    const subDates = subsenales.fechas.map(parseDate);
    return { dates, rows, layers, subDates };
  }, [historia, subsenales]);
  const x = scaleTime().domain([model.dates[0], model.dates[model.dates.length - 1]]).range([0, iw]);
  const yP = scaleLinear().domain([0, 1]).range([probsH, 0]);
  const spyVals = historia.spy.filter(isNum);
  const ySpy = scaleLinear()
    .domain([Math.min(...spyVals) * 0.92, Math.max(...spyVals) * 1.05]).range([spyH, 0]);
  const subVals = (subsenales.series[subsignal] ?? []).filter(isNum);
  const ySub = scaleLinear().domain([0, 100]).range([subH, 0]);
  const colors = [C.positive, C.alert, C.risk];
  const labels = ["Calma", "Transición", "Estrés"];
  const areaGen = area<[number, number]>()
    .x((_, i) => x(model.dates[i])).y0((d) => yP(d[0])).y1((d) => yP(d[1]));
  const spyPath = line<{ d: Date; v: number | null }>()
    .defined((p) => p.v != null).x((p) => x(p.d)).y((p) => ySpy(p.v as number))(
      model.dates.map((d, i) => ({ d, v: historia.spy[i] }))) ?? undefined;
  const subPath = line<{ d: Date; v: number | null }>()
    .defined((p) => p.v != null).x((p) => x(p.d)).y((p) => ySub(p.v as number))(
      model.subDates.map((d, i) => ({ d, v: subsenales.series[subsignal]?.[i] ?? null }))) ?? undefined;
  const bisectDate = useMemo(() => bisector<Date, Date>((d) => d).center, []);
  const pointer = usePointer(svgRef, (px, py) => {
    const i = Math.max(0, Math.min(model.dates.length - 1, bisectDate(model.dates, x.invert(px - m.l))));
    setHover(i);
    setTip({
      x: px, y: py, title: historia.fechas[i],
      rows: [
        { label: "P(calma)", value: fmtPct(historia.p_calma[i], 1), color: C.positive },
        { label: "P(transición)", value: fmtPct(historia.p_transicion[i], 1), color: C.alert },
        { label: "P(estrés)", value: fmtPct(historia.p_estres[i], 1), color: C.risk },
        { label: "SPY", value: fmtNum(historia.spy[i], 0) },
        { label: "Score legado 0–100", value: fmtNum(historia.score[i], 1) },
      ],
    });
  }, () => { setTip(null); setHover(null); });
  const subOptions = Object.keys(subsenales.series).map((k) => ({
    value: k, label: etiqueta(k),
  }));
  return (
    <ChartFrame
      title="Probabilidades filtradas del HMM (3 estados) y trayectoria del SPY"
      subtitle="Solo probabilidades filtradas —sin suavizar, sin mirar el futuro—. El régimen recorta drawdown en ablación, pero no cumplió los umbrales predefinidos: defaults apagados."
      footnote="Features: log-VIX, volatilidad realizada 21d, crédito HYG/IEF, pendiente TNX−IRX y absorption ratio. El sub-panel muestra subseñales de estrés en escala score 0–100 (así están exportadas; no son valores crudos de VIX ni absorption ratio). El score 0–100 legado va en el tooltip y en su bloque separado, como contexto histórico."
      controls={
        <select className="search-input" value={subsignal} aria-label="Subseñal de estrés"
          onChange={(e) => setSubsignal(e.target.value)} style={{ minWidth: 0 }}>
          {subOptions.map((o) => <option key={o.value} value={o.value}>{o.label} (score)</option>)}
        </select>
      }
      legend={<Legend items={[
        ...labels.map((l, i) => ({ id: l, label: l, color: colors[i] })),
        { id: "spy", label: "SPY", color: C.benchmark },
        { id: "sub", label: `${etiqueta(subsignal)} (score 0–100)`, color: C.plum },
      ]} />}
    >
      <div className="chart-body" ref={ref}>
        <svg height={height} ref={svgRef} {...pointer} role="img"
          aria-label="Probabilidades de régimen HMM y SPY">
          <g transform={`translate(${m.l},${m.t})`}>
            {model.layers.map((layer, i) => (
              <path key={layer.key} d={areaGen(layer as never) ?? undefined}
                fill={colors[i]} opacity={0.78} stroke="#faf9f6" strokeWidth={0.4} />
            ))}
            <GridY scale={yP} width={iw} ticks={2} formatTick={(v) => fmtPct(v, 0)} />
            <text className="axis-label" x={-40} y={-4}>P(régimen)</text>
            <g transform={`translate(0,${probsH + gap})`}>
              {model.rows.map((r, i) => {
                const dom = r.estres > 0.5 ? C.risk : r.calma > 0.5 ? C.positive : null;
                if (!dom || i === 0) return null;
                return (
                  <rect key={i} x={x(model.dates[i - 1])} width={Math.max(1, x(model.dates[i]) - x(model.dates[i - 1]))}
                    y={0} height={spyH} fill={dom} opacity={0.07} />
                );
              })}
              <GridY scale={ySpy} width={iw} ticks={3} formatTick={(v) => fmtNum(v, 0)} />
              <path d={spyPath} fill="none" stroke={C.benchmark} strokeWidth={1.8} />
              <text className="axis-label" x={-40} y={-6}>SPY</text>
            </g>
            <g transform={`translate(0,${probsH + gap + spyH + gap})`}>
              <GridY scale={ySub} width={iw} ticks={2} formatTick={(v) => fmtNum(v, 0)} />
              <path d={subPath} fill="none" stroke={C.plum} strokeWidth={1.6} />
              <text className="axis-label" x={-40} y={-6}>Score</text>
              {subVals.length === 0 && (
                <text x={8} y={30} style={{ fontSize: 12.5, fill: C.metadata }}>
                  Subseñal no exportada en este corte.
                </text>
              )}
            </g>
            {x.ticks(6).map((d, i) => (
              <text key={i} x={x(d)} y={probsH + gap + spyH + gap + subH + 20} textAnchor="middle"
                style={{ fontFamily: "var(--font-mono)", fontSize: 10.5, fill: C.metadata }}>{fmtDate(d)}</text>
            ))}
            {hover != null && (
              <line x1={x(model.dates[hover])} x2={x(model.dates[hover])}
                y1={0} y2={probsH + gap + spyH + gap + subH}
                stroke={C.metadata} strokeDasharray="3 3" />
            )}
          </g>
        </svg>
        <ChartTooltip tip={tip} containerWidth={width} />
      </div>
    </ChartFrame>
  );
}
