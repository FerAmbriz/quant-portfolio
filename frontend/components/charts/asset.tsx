"use client";
// Gráficas Asset-Level y estimación (fases C-G). D3 matemática,
// React SVG, identidad editorial clara. Color con significado:
// verde favorable, rojo riesgo, azul modelo, gris benchmark.
import { useMemo, useState } from "react";
import {
  C, ChartFrame, EmptyState, GridY, isNum, line, parseDate,
  scaleLinear, scaleTime, useChartDimensions, extent, fmtPct, fmtNum,
} from "./infra";
import { etiqueta } from "../../lib/data";
import type { BloqueActivos, FactorProxyRow, FichaActivo } from "../../lib/assets";

const M = { top: 10, right: 70, bottom: 30, left: 52 };

export interface BarRow {
  label: string; value: number | null; color?: string;
  lo?: number | null; hi?: number | null; nota?: string;
}

/** Barras horizontales divergentes con IC opcional. */
export function HBars({ title, subtitle, footnote, rows, fmt }: {
  title: string; subtitle?: string; footnote?: string;
  rows: BarRow[]; fmt: (v: number | null | undefined) => string;
}) {
  const { ref, width } = useChartDimensions<HTMLDivElement>(Math.max(120, rows.length * 30 + 50));
  const vals = rows.flatMap((r) => [r.value, r.lo, r.hi]).filter(isNum);
  if (!vals.length) return <EmptyState>Sin datos para {title}.</EmptyState>;
  const lo = Math.min(0, ...vals), hi = Math.max(0, ...vals);
  const x = scaleLinear().domain([lo, hi]).nice()
    .range([150, Math.max(220, width - 90)]);
  const rowH = 30;
  const h = rows.length * rowH + 36;
  return (
    <ChartFrame title={title} subtitle={subtitle} footnote={footnote}>
      <div ref={ref} className="chart-body">
        <svg width={width} height={h} role="img" aria-label={title}>
          <line x1={x(0)} x2={x(0)} y1={4} y2={h - 28} stroke={C.hairline} />
          {rows.map((r, i) => {
            const y = 8 + i * rowH;
            const v = r.value ?? 0;
            return (
              <g key={i}>
                <text x={142} y={y + 13} textAnchor="end" className="direct-label"
                  fill={C.secondary} fontSize={11.5}>{r.label}</text>
                {isNum(r.value) && (
                  <rect x={Math.min(x(0), x(v))} y={y + 3}
                    width={Math.max(1, Math.abs(x(v) - x(0)))} height={11}
                    fill={r.color ?? (v >= 0 ? C.accent : C.risk)} rx={2} />
                )}
                {isNum(r.lo) && isNum(r.hi) && (
                  <g stroke={C.ink} strokeWidth={1.4}>
                    <line x1={x(r.lo)} x2={x(r.hi)} y1={y + 8.5} y2={y + 8.5} />
                    <line x1={x(r.lo)} x2={x(r.lo)} y1={y + 4} y2={y + 13} />
                    <line x1={x(r.hi)} x2={x(r.hi)} y1={y + 4} y2={y + 13} />
                  </g>
                )}
                <text x={x(v) + (v >= 0 ? 6 : -6)} y={y + 13}
                  textAnchor={v >= 0 ? "start" : "end"}
                  className="direct-label" fill={C.ink} fontSize={11.5}>
                  {fmt(r.value)}{r.nota ? ` ${r.nota}` : ""}
                </text>
              </g>
            );
          })}
          <g className="axis">
            {x.ticks(5).map((t, i) => (
              <text key={i} x={x(t)} y={h - 8} textAnchor="middle">{fmt(t)}</text>
            ))}
          </g>
        </svg>
      </div>
    </ChartFrame>
  );
}

/** Series temporales mensuales (rolling / pronóstico vol / régimen). */
export function MultiLine({ title, subtitle, footnote, fechas, series, fmt }: {
  title: string; subtitle?: string; footnote?: string;
  fechas: string[];
  series: { id: string; label: string; color: string; dashed?: boolean;
            values: (number | null)[] }[];
  fmt: (v: number | null | undefined) => string;
}) {
  const { ref, width, height } = useChartDimensions<HTMLDivElement>(260);
  const [hidden, setHidden] = useState<Set<string>>(new Set());
  const visible = series.filter((s) => !hidden.has(s.id));
  const vals = visible.flatMap((s) => s.values).filter(isNum);
  const fechasD = fechas.map(parseDate);
  const x = scaleTime().domain(extent(fechasD) as [Date, Date])
    .range([M.left, Math.max(200, width - M.right)]);
  const y = scaleLinear()
    .domain(vals.length ? [Math.min(0, ...vals), Math.max(0, ...vals)] : [0, 1])
    .nice().range([height - M.bottom, M.top]);
  const gen = line<[Date, number]>()
    .x((d) => x(d[0])).y((d) => y(d[1]));
  if (!fechas.length || !vals.length)
    return <EmptyState>Sin serie para {title}.</EmptyState>;
  return (
    <ChartFrame title={title} subtitle={subtitle} footnote={footnote}
      legend={
        <div className="chart-legend">
          {series.map((s) => (
            <button key={s.id} type="button"
              className={`legend-item${hidden.has(s.id) ? " off" : ""}`}
              aria-pressed={!hidden.has(s.id)}
              onClick={() => setHidden((h) => {
                const n = new Set(h);
                if (n.has(s.id)) n.delete(s.id); else n.add(s.id);
                return n;
              })}>
              <span className="swatch" style={{ background: s.color }} />
              {s.label}
            </button>
          ))}
        </div>
      }>
      <div ref={ref} className="chart-body">
        <svg width={width} height={height} role="img" aria-label={title}>
          <g transform={`translate(${M.left},0)`}>
            <GridY scale={y} width={Math.max(0, width - M.left - M.right)}
              formatTick={(v) => fmt(v)} />
          </g>
          {visible.map((s) => {
            const pts = fechasD.map((d, i) => [d, s.values[i]] as
              [Date, number | null]).filter((p): p is [Date, number] => isNum(p[1]));
            const last = pts[pts.length - 1];
            return (
              <g key={s.id}>
                <path d={gen(pts) ?? ""} fill="none" stroke={s.color}
                  strokeWidth={1.8} strokeDasharray={s.dashed ? "5 4" : undefined} />
                {last && (
                  <text x={x(last[0]) + 6} y={y(last[1]) + 4}
                    className="direct-label" fill={s.color} fontSize={11.5}>
                    {fmt(last[1])}
                  </text>
                )}
              </g>
            );
          })}
          <g className="axis">
            {x.ticks(6).map((t, i) => (
              <text key={i} x={x(t)} y={height - 8} textAnchor="middle">
                {t.getUTCFullYear()}
              </text>
            ))}
          </g>
        </svg>
      </div>
    </ChartFrame>
  );
}

export function MuDecomposition({ ficha }: { ficha: FichaActivo }) {
  const d = ficha.retorno_esperado.descomposicion_anchor8;
  const alt = ficha.retorno_esperado.estimadores_alternativos_no_aditivos;
  return (
    <>
      <HBars
        title="Descomposición del μ activo (anchor8, aditiva hasta el clip)"
        subtitle="Componentes que sí se suman; el clip [−2%,16%] es el paso no lineal final."
        footnote={d.nota}
        fmt={(v) => fmtPct(v, 1)}
        rows={[
          { label: "0.3 × media histórica", value: d.componente_media, color: C.market },
          { label: "0.7 × ancla 8%", value: d.componente_ancla_8pct, color: C.benchmark },
          { label: "Tilt momentum 12-1", value: d.tilt_momentum },
          { label: "μ pre-clip", value: d.mu_pre_clip, color: C.teal },
          { label: "μ esperado activo", value: d.mu_esperado_activo, color: C.accent },
        ]} />
      <HBars
        title="Estimadores alternativos (independientes, no aditivos)"
        subtitle="Cada barra es otro estimador completo de μ; no se suman entre sí ni con el anchor8."
        footnote={`${alt.estado}. Posterior bayesiano/intervalos creíbles: ${alt.posterior_estado}.`}
        fmt={(v) => fmtPct(v, 1)}
        rows={[
          { label: "Anchor8 activo", value: d.mu_esperado_activo, color: C.accent },
          { label: "Prior por clase", value: alt.prior_clase_rf_mas_prima, color: C.teal },
          { label: "BL Π equilibrio", value: alt.black_litterman_pi, color: C.indigo },
          { label: "BL posterior views", value: alt.black_litterman_posterior_views_momentum, color: C.plum },
          { label: "CAPM experimental", value: alt.capm_rf_beta_prima_experimental, color: C.alert },
        ]} />
    </>
  );
}

export function RiskProfile({ ficha }: { ficha: FichaActivo }) {
  const r = ficha.riesgo;
  const ref = r.portafolio_moderado_referencia;
  return (
    <HBars
      title="Perfil de riesgo: activo vs portafolio moderado"
      subtitle="Volatilidades anualizadas y colas diarias en la ventana de estimación."
      footnote="VaR/CVaR históricos 1 día; EVT POT-GPD en la tabla de riesgo. Gris = portafolio de referencia."
      fmt={(v) => fmtPct(v, 1)}
      rows={[
        { label: "Vol histórica activo", value: r.vol_hist_anual_ventana, color: C.risk },
        { label: "Vol EWMA activo", value: r.vol_ewma_anual, color: C.alert },
        { label: "Vol GARCH activo", value: r.vol_garch_anual, color: C.bronze },
        { label: "Vol portafolio moderado", value: ref.vol_anual, color: C.market },
        { label: "Downside dev activo", value: r.downside_dev_anual, color: C.plum },
        { label: "VaR95 activo 1d", value: r.var95_hist_1d, color: C.risk },
        { label: "CVaR95 activo 1d", value: r.cvar95_hist_1d, color: C.risk },
        { label: "CVaR95 portafolio 1d", value: ref.cvar95_hist_1d, color: C.market },
      ]} />
  );
}

export function FactorForest({ filas }: { filas: FactorProxyRow[] }) {
  const rows = filas.filter((f) => f.factor !== "alfa_proxy").map((f) => ({
    label: etiqueta(f.factor), value: f.coef, lo: f.ic95_lo, hi: f.ic95_hi,
    color: C.accent,
    nota: isNum(f.p_valor) ? (f.p_valor < 0.05 ? "p<0.05" : "n.s.") : "",
  }));
  if (!rows.length) return <EmptyState>Sin regresión factorial proxy (observaciones insuficientes).</EmptyState>;
  const alfa = filas.find((f) => f.factor === "alfa_proxy");
  return (
    <HBars
      title="Exposiciones factoriales proxy con IC95"
      subtitle={`Regresión OLS sobre promedios de ETFs — proxies, no Fama-French formal. R²=${fmtNum(alfa?.r2, 2)}, n=${alfa?.n_obs ?? "—"}, ${alfa?.ventana_desde ?? ""} → ${alfa?.ventana_hasta ?? ""}.`}
      footnote="Value/size/profitability/investment/quality/carry/macro formales: no disponibles sin fuente externa de factores."
      fmt={(v) => fmtNum(v, 2)} rows={rows} />
  );
}

export function CorrelationHeatmap({ bloque }: { bloque: BloqueActivos }) {
  const { tickers, matriz } = bloque.correlacion;
  const cell = tickers.length > 24 ? 11 : 20;
  const size = tickers.length * cell;
  const color = (v: number | null | undefined) => {
    if (!isNum(v)) return "#eee";
    const a = Math.min(1, Math.abs(v));
    return v >= 0 ? `rgba(29,78,216,${0.08 + a * 0.85})`
      : `rgba(185,28,28,${0.08 + a * 0.85})`;
  };
  return (
    <ChartFrame
      title="Matriz de correlación (ventana de estimación)"
      subtitle="Azul correlación positiva, rojo negativa; intensidad = magnitud. Orden del universo, sin reordenar por cluster."
      footnote={`Σ Ledoit-Wolf se construye sobre esta estructura; espectro y λ₊ de Marchenko-Pastur abajo. ${tickers.length} activos.`}>
      <div className="chart-body" style={{ overflowX: "auto" }}>
        <svg width={size + 46} height={size + 46} role="img"
          aria-label="Matriz de correlación">
          {tickers.map((t, i) => (
            <text key={`y${t}`} x={42} y={46 + i * cell + cell / 2 + 3}
              textAnchor="end" fontSize={9} fill={C.metadata}
              fontFamily="var(--font-mono)">{t}</text>
          ))}
          {tickers.map((t, j) => (
            <text key={`x${t}`} x={46 + j * cell + cell / 2} y={42}
              textAnchor="end" fontSize={9} fill={C.metadata}
              fontFamily="var(--font-mono)"
              transform={`rotate(-45 ${46 + j * cell + cell / 2} 42)`}>{t}</text>
          ))}
          {matriz.map((fila, i) => fila.map((v, j) => (
            <rect key={`${i}-${j}`} x={46 + j * cell} y={46 + i * cell}
              width={cell - 1} height={cell - 1} fill={color(v)}>
              <title>{tickers[i]}–{tickers[j]}: {fmtNum(v, 2)}</title>
            </rect>
          )))}
        </svg>
      </div>
    </ChartFrame>
  );
}

export function SpectralChart({ bloque }: { bloque: BloqueActivos }) {
  const eig = bloque.espectro.eigenvalues_corr.filter(isNum);
  const rows = eig.slice(0, 20).map((v, i) => ({
    label: `λ${i + 1}`, value: v,
    color: isNum(bloque.espectro.lambda_plus_mp) &&
      v > (bloque.espectro.lambda_plus_mp as number) ? C.accent : C.market,
  }));
  return (
    <HBars
      title="Espectro de la correlación vs Marchenko-Pastur"
      subtitle={`Azul = sobre λ₊=${fmtNum(bloque.espectro.lambda_plus_mp, 2)} (estructura); gris = indistinguible de ruido. PC1 explica ${fmtPct(bloque.espectro.var_explicada_pc1, 1)}.`}
      footnote={`N=${bloque.espectro.n_activos}, T=${bloque.espectro.t_obs} días. Denoising MP experimental apagado.`}
      fmt={(v) => fmtNum(v, 1)} rows={rows} />
  );
}

export function VolForecastChart({ bloque }: { bloque: BloqueActivos }) {
  const ev = bloque.evaluacion_pronostico_vol;
  return (
    <MultiLine
      title="Evaluación de pronóstico de volatilidad (causal)"
      subtitle={`Pronóstico fin de mes vs realizada 21d siguientes, promedio entre activos. RMSE histórica ${fmtPct(ev.rmse_hist_medio, 1)} vs EWMA ${fmtPct(ev.rmse_ewma_medio, 1)}.`}
      footnote={ev.nota}
      fechas={ev.filas.map((f) => f.fecha)}
      fmt={(v) => fmtPct(v, 0)}
      series={[
        { id: "real", label: "Realizada 21d", color: C.benchmark,
          values: ev.filas.map((f) => f.realizada_media) },
        { id: "hist", label: "Pronóstico histórica 252d", color: C.market, dashed: true,
          values: ev.filas.map((f) => f.pron_hist_media) },
        { id: "ewma", label: "Pronóstico EWMA", color: C.accent,
          values: ev.filas.map((f) => f.pron_ewma_media) },
      ]} />
  );
}

export function CounterfactualChart({ ficha }: { ficha: FichaActivo }) {
  const c = ficha.contrafactual;
  const filas = [
    ["Sharpe esperado", "sharpe_esperado", (v: number | null | undefined) => fmtNum(v, 3)],
    ["Vol anual", "vol_anual", (v: number | null | undefined) => fmtPct(v, 1)],
    ["CVaR95 1d", "cvar95_hist_1d", (v: number | null | undefined) => fmtPct(v, 2)],
    ["MaxDD ventana", "max_drawdown_ventana_pesos_fijos", (v: number | null | undefined) => fmtPct(v, 1)],
    ["Ratio diversificación", "ratio_diversificacion", (v: number | null | undefined) => fmtNum(v, 3)],
  ] as const;
  return (
    <div>
      {filas.map(([label, key, fmt]) => (
        <HBars key={key} title={`Contrafactual: ${label}`}
          subtitle={key === "sharpe_esperado"
            ? "Retirar el activo: directo renormalizado vs reoptimizado sin él, mismos supuestos in-sample." : undefined}
          footnote={key === "ratio_diversificacion" ? c.nota : undefined}
          fmt={fmt}
          rows={[
            { label: "Base moderado", value: c.base_moderado[key] ?? null, color: C.benchmark },
            { label: "Eliminación directa", value: c.eliminacion_directa[key] ?? null, color: C.alert },
            { label: "Reoptimizado sin activo", value: c.reoptimizado_sin_activo[key] ?? null, color: C.accent },
          ]} />
      ))}
    </div>
  );
}

export function PboChart({ pbo }: {
  pbo?: { pbo?: number | null; frecuencia_seleccion_is?: Record<string, number | null>;
          sharpe_is_elegida_media?: number | null;
          sharpe_oos_elegida_media?: number | null } | null;
}) {
  const freq = pbo?.frecuencia_seleccion_is ?? {};
  const rows = Object.entries(freq)
    .sort((a, b) => (b[1] ?? 0) - (a[1] ?? 0))
    .map(([k, v]) => ({
      label: etiqueta(k), value: v,
      color: k === "equal_weight" ? C.benchmark : C.accent,
    }));
  const degradacion = useMemo(() => ([
    { label: "Sharpe elegida IS", value: pbo?.sharpe_is_elegida_media ?? null, color: C.market },
    { label: "Sharpe elegida OOS", value: pbo?.sharpe_oos_elegida_media ?? null, color: C.risk },
  ]), [pbo]);
  if (!rows.length) return <EmptyState>Sin PBO/CSCV en este corte.</EmptyState>;
  return (
    <>
      <HBars title={`PBO/CSCV = ${fmtNum(pbo?.pbo, 3)}: frecuencia de selección in-sample`}
        subtitle="Qué estrategia gana cada mitad IS; si la ganadora rota, la selección es ruido."
        footnote="Diagnóstico experimental; no cambia defaults. PBO alto = sesgo de selección."
        fmt={(v) => fmtPct(v, 0)} rows={rows} />
      <HBars title="Degradación IS → OOS de la estrategia elegida"
        subtitle="El Sharpe medio de la ganadora in-sample contra su Sharpe en la otra mitad."
        fmt={(v) => fmtNum(v, 2)} rows={degradacion} />
    </>
  );
}
