"use client";
// Contraste por activo: cada ETF/acción solo (buy&hold 100%) contra el
// perfil moderado, 1/N y SPY, sobre la MISMA ventana OOS del
// walk-forward. Datos: assets.json -> universos[u].contraste (carga
// diferida, mismo patrón que asset-module). El universo viene del
// selector global (prop); esta sección no tiene selector propio.
import { useEffect, useMemo, useRef, useState } from "react";
import {
  loadAssets, type AssetsData, type ContrasteActivo,
  type ContrasteReferencia,
} from "../lib/assets";
import {
  C, ChartFrame, ChartTooltip, Delaunay, EmptyState, GridY, Legend,
  fmtNum, fmtPct, fmtSigned, isNum, scaleLinear, useChartDimensions,
  usePointer, type TooltipState,
} from "./charts/infra";
import { DataTable, Segmented, type Column } from "./ui";

type FiltroTipo = "todos" | "ETF" | "accion";

interface Fila extends ContrasteActivo {
  d_sharpe_moderado: number | null;
  d_sharpe_1n: number | null;
  veredicto: string;
}

/** Veredicto corto con reglas explícitas (también impresas bajo la
 * tabla): compara CAGR y Sharpe del activo solo contra el moderado. */
function veredicto(a: ContrasteActivo, mod?: ContrasteReferencia): string {
  if (!mod || !isNum(a.cagr) || !isNum(a.sharpe) ||
      !isNum(mod.cagr) || !isNum(mod.sharpe)) return "sin referencia";
  const ganaRetorno = a.cagr > mod.cagr;
  const ganaSharpe = a.sharpe > mod.sharpe;
  const base = ganaRetorno && ganaSharpe
    ? "gana retorno y Sharpe, concentra riesgo"
    : ganaRetorno
      ? "gana retorno, pierde eficiencia"
      : ganaSharpe
        ? "defensivo: menos retorno, mejor Sharpe"
        : "no compensa solo";
  return isNum(a.max_drawdown) && a.max_drawdown < -0.4
    ? `${base} · DD severo` : base;
}

const colorTipo = (tipo: string | null) =>
  tipo === "ETF" ? C.accent : C.market;

export function ContrastSection({ universe }: { universe: string }) {
  const [assets, setAssets] = useState<AssetsData | null>(null);
  const [error, setError] = useState(false);
  const [filtro, setFiltro] = useState<FiltroTipo>("todos");

  useEffect(() => {
    loadAssets().then((a) => { if (a) setAssets(a); else setError(true); });
  }, []);

  const clave = universe === "etf_clean" ? "etf_clean" : "combined";
  const contraste = assets?.universos?.[clave]?.contraste ?? null;
  const refs = contraste?.referencias ?? {};
  const mod = refs.moderado;
  const ew = refs.equal_weight;
  const spy = refs.spy;

  const filas = useMemo<Fila[]>(() => {
    if (!contraste) return [];
    return contraste.activos
      .map((a) => ({
        ...a,
        d_sharpe_moderado: isNum(a.sharpe) && isNum(mod?.sharpe)
          ? a.sharpe - (mod.sharpe as number) : null,
        d_sharpe_1n: isNum(a.sharpe) && isNum(ew?.sharpe)
          ? a.sharpe - (ew.sharpe as number) : null,
        veredicto: veredicto(a, mod),
      }))
      .sort((x, y) => (y.sharpe ?? -Infinity) - (x.sharpe ?? -Infinity));
  }, [contraste, mod, ew]);

  const visibles = useMemo(
    () => filtro === "todos" ? filas : filas.filter((f) => f.tipo === filtro),
    [filas, filtro]);
  const hayAcciones = useMemo(
    () => filas.some((f) => f.tipo === "accion"), [filas]);

  const conteos = useMemo(() => {
    if (!mod) return null;
    const n = filas.length;
    const ganaCagr = filas.filter(
      (f) => isNum(f.cagr) && isNum(mod.cagr) && f.cagr > (mod.cagr as number)).length;
    const ganaSharpeMod = filas.filter(
      (f) => isNum(f.sharpe) && isNum(mod.sharpe) && f.sharpe > (mod.sharpe as number)).length;
    const ganaSharpe1n = isNum(ew?.sharpe) ? filas.filter(
      (f) => isNum(f.sharpe) && f.sharpe > (ew.sharpe as number)).length : null;
    const ddPeor = filas.filter(
      (f) => isNum(f.max_drawdown) && isNum(mod.max_drawdown) &&
        f.max_drawdown < (mod.max_drawdown as number)).length;
    const volMenor = filas.filter(
      (f) => isNum(f.vol) && isNum(mod.vol) && f.vol < (mod.vol as number)).length;
    return { n, ganaCagr, ganaSharpeMod, ganaSharpe1n, ddPeor, volMenor };
  }, [filas, mod, ew]);

  if (error) return <EmptyState>No se pudo cargar assets.json: el contraste degrada sin romper el resto.</EmptyState>;
  if (!assets) return <EmptyState>Cargando contraste por activo (assets.json, carga diferida)…</EmptyState>;
  if (!contraste || !filas.length) {
    return <EmptyState>Este corte no trae bloque de contraste para {clave} (falta oos_daily_returns.csv o el exportador es anterior a esta sección).</EmptyState>;
  }

  const v = contraste.ventana;
  const columnas: Column<Fila>[] = [
    {
      key: "ticker", label: "Activo", value: (r) => r.ticker,
      render: (r) => (
        <span>
          <a className="ticker" href={`#activo/${r.ticker}`}>{r.ticker}</a>
          {r.nombre ? <span className="note"> {r.nombre}</span> : null}
        </span>
      ),
    },
    {
      key: "tipo", label: "Tipo", value: (r) => r.tipo ?? "",
      render: (r) => <span className="tag">{r.tipo === "ETF" ? "ETF" : "acción"}</span>,
    },
    { key: "sharpe", label: "Sharpe", value: (r) => r.sharpe, render: (r) => fmtNum(r.sharpe) },
    { key: "cagr", label: "CAGR", value: (r) => r.cagr, render: (r) => fmtPct(r.cagr) },
    { key: "vol", label: "Vol", value: (r) => r.vol, render: (r) => fmtPct(r.vol) },
    { key: "maxdd", label: "Max DD", value: (r) => r.max_drawdown, render: (r) => fmtPct(r.max_drawdown) },
    { key: "cvar", label: "CVaR95 1d", value: (r) => r.cvar95_hist_1d, render: (r) => fmtPct(r.cvar95_hist_1d, 2) },
    { key: "peso", label: "Peso moderado", value: (r) => r.peso_moderado, render: (r) => fmtPct(r.peso_moderado) },
    { key: "contrib", label: "Contrib. riesgo", value: (r) => r.contrib_riesgo_moderado, render: (r) => fmtPct(r.contrib_riesgo_moderado) },
    {
      key: "dmod", label: "ΔSharpe vs moderado", value: (r) => r.d_sharpe_moderado,
      render: (r) => <span className={isNum(r.d_sharpe_moderado) ? (r.d_sharpe_moderado >= 0 ? "pos" : "neg") : undefined}>{fmtSigned(r.d_sharpe_moderado)}</span>,
    },
    {
      key: "d1n", label: "ΔSharpe vs 1/N", value: (r) => r.d_sharpe_1n,
      render: (r) => <span className={isNum(r.d_sharpe_1n) ? (r.d_sharpe_1n >= 0 ? "pos" : "neg") : undefined}>{fmtSigned(r.d_sharpe_1n)}</span>,
    },
    {
      key: "veredicto", label: "Veredicto (regla)", value: (r) => r.veredicto,
      sortable: false,
      render: (r) => <span className="note-cell">{r.veredicto}</span>,
    },
  ];

  return (
    <div>
      <p className="body">
        <strong>Cómo leerlo:</strong> cada activo se evalúa <strong>solo,
        100% buy&amp;hold sin rebalanceo</strong>, sobre la misma ventana
        fuera de muestra del walk-forward ({v.desde} → {v.hasta},{" "}
        {isNum(v.n_dias) ? v.n_dias.toLocaleString("es") : "—"} días), y se
        contrasta con tres referencias de esa ventana: el{" "}
        <strong>perfil moderado</strong> (el modelo complejo, con costos),
        <strong> 1/N</strong> (equal weight, con costos) y{" "}
        <strong>SPY buy&amp;hold</strong> (sin costos, como los activos).
        Arriba-izquierda en la gráfica = más Sharpe con menos volatilidad.
        Peso y contribución al riesgo son la foto del corte actual, no
        promedios de la ventana.
      </p>
      {conteos && mod && (
        <p className="verdict-line">
          En esta ventana, <strong>{conteos.ganaCagr} de {conteos.n}</strong>{" "}
          activos solos ganaron al moderado en CAGR y{" "}
          <strong>{conteos.ganaSharpeMod}</strong> en Sharpe
          {conteos.ganaSharpe1n !== null && (
            <> (solo <strong>{conteos.ganaSharpe1n}</strong> superan el
            Sharpe de 1/N)</>
          )}
          , pero <strong>{conteos.ddPeor}</strong> tuvieron un drawdown
          máximo peor que el del moderado ({fmtPct(mod.max_drawdown)}) y
          solo <strong>{conteos.volMenor}</strong> fueron menos volátiles
          que él ({fmtPct(mod.vol)}). Un activo individual puede ganar en
          retorno; lo que pierde es diversificación: su caída y su cola son
          las de una sola posición. Y la complejidad cobra su precio en
          rotación: el moderado gira {fmtNum(mod.turnover_anual)}×/año
          (una vía) frente a {fmtNum(ew?.turnover_anual)}×/año de 1/N y 0
          del buy&amp;hold — sin contar que al activo ni siquiera se le
          cobra la compra inicial.
        </p>
      )}

      <div className="table-wrap">
        <div className="table-scroll">
          <table>
            <thead>
              <tr>
                <th>Referencia (ventana OOS)</th><th>Sharpe</th><th>CAGR</th>
                <th>Vol</th><th>Max DD</th><th>Turnover anual</th>
              </tr>
            </thead>
            <tbody>
              {[mod, ew, spy].filter(Boolean).map((r) => (
                <tr key={(r as ContrasteReferencia).estrategia} className="highlight">
                  <td>{(r as ContrasteReferencia).etiqueta}</td>
                  <td>{fmtNum(r?.sharpe)}</td>
                  <td>{fmtPct(r?.cagr)}</td>
                  <td>{fmtPct(r?.vol)}</td>
                  <td>{fmtPct(r?.max_drawdown)}</td>
                  <td>{fmtNum(r?.turnover_anual)}×</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {hayAcciones && (
        <div className="control-row">
          <span className="control-label">Mostrar</span>
          <Segmented<FiltroTipo>
            ariaLabel="Filtrar por tipo de activo" value={filtro}
            onChange={setFiltro}
            options={[
              { value: "todos", label: "Todos" },
              { value: "ETF", label: "ETFs" },
              { value: "accion", label: "Acciones" },
            ]}
          />
        </div>
      )}

      <ContrasteScatter filas={visibles} mod={mod} ew={ew} spy={spy} />

      <DataTable
        columns={columnas} rows={visibles} rowKey={(r) => r.ticker}
        searchable={(r) => `${r.ticker} ${r.nombre ?? ""} ${r.tipo ?? ""} ${r.sector ?? ""} ${r.clase_activo ?? ""}`}
        searchPlaceholder="Buscar ticker, nombre o sector…"
        maxHeight={560}
      />
      <p className="note">
        Orden inicial: Sharpe descendente; clic en un encabezado reordena.
        El ticker enlaza a su ficha (#activo/TICKER). Regla del veredicto,
        sin caja negra: compara CAGR y Sharpe del activo solo contra el
        moderado — gana ambos → «gana retorno y Sharpe, concentra riesgo»;
        solo CAGR → «gana retorno, pierde eficiencia»; solo Sharpe →
        «defensivo»; ninguno → «no compensa solo»; y se añade «DD severo»
        si el drawdown máximo supera −40%. Sharpe/Sortino en exceso sobre{" "}
        {contraste.rf_descripcion}. CVaR95 1d histórico sobre la ventana.
      </p>

      <div className="limit-box">
        <strong>Limitantes del contraste.</strong>
        <ul>
          {contraste.caveats.map((c, i) => <li key={i}>{c}</li>)}
          {contraste.notas.map((n, i) => <li key={`n${i}`}>{n}</li>)}
        </ul>
      </div>
    </div>
  );
}

interface Punto {
  id: string; label: string; vol: number; sharpe: number;
  color: string; esRef: boolean; fila?: Fila; ref?: ContrasteReferencia;
}

function ContrasteScatter({
  filas, mod, ew, spy,
}: {
  filas: Fila[];
  mod?: ContrasteReferencia; ew?: ContrasteReferencia;
  spy?: ContrasteReferencia;
}) {
  const height = 420;
  const { ref, width } = useChartDimensions<HTMLDivElement>(height);
  const [tip, setTip] = useState<TooltipState | null>(null);
  const [hover, setHover] = useState<string | null>(null);
  const svgRef = useRef<SVGSVGElement>(null);
  const m = { l: 52, r: 18, t: 16, b: 46 };
  const iw = Math.max(160, width - m.l - m.r), ih = height - m.t - m.b;

  const puntos = useMemo<Punto[]>(() => {
    const pts: Punto[] = filas
      .filter((f) => isNum(f.vol) && isNum(f.sharpe))
      .map((f) => ({
        id: f.ticker, label: f.ticker, vol: f.vol as number,
        sharpe: f.sharpe as number, color: colorTipo(f.tipo),
        esRef: false, fila: f,
      }));
    const refs: [string, ContrasteReferencia | undefined, string][] = [
      ["ref-moderado", mod, C.accent],
      ["ref-1n", ew, C.benchmark],
      ["ref-spy", spy, C.market],
    ];
    for (const [id, r, color] of refs) {
      if (r && isNum(r.vol) && isNum(r.sharpe)) {
        pts.push({
          id, label: r.etiqueta, vol: r.vol, sharpe: r.sharpe,
          color, esRef: true, ref: r,
        });
      }
    }
    return pts;
  }, [filas, mod, ew, spy]);

  const x = useMemo(() => scaleLinear()
    .domain([0, Math.max(0.1, ...puntos.map((p) => p.vol)) * 1.08])
    .range([0, iw]), [puntos, iw]);
  const y = useMemo(() => {
    const vals = puntos.map((p) => p.sharpe);
    const lo = Math.min(0, ...vals), hi = Math.max(...vals, 0.1);
    const pad = (hi - lo) * 0.08 || 0.1;
    return scaleLinear().domain([lo - pad, hi + pad]).range([ih, 0]);
  }, [puntos, ih]);
  const delaunay = useMemo(() => puntos.length > 2
    ? Delaunay.from(puntos.map(
        (p) => [x(p.vol), y(p.sharpe)] as [number, number]))
    : null, [puntos, x, y]);

  const pointer = usePointer(svgRef, (px, py) => {
    if (!delaunay) return;
    const p = puntos[delaunay.find(px - m.l, py - m.t)];
    if (!p) return;
    setHover(p.id);
    const f = p.fila, r = p.ref;
    setTip({
      x: px, y: py,
      title: f ? `${f.ticker}${f.nombre ? ` · ${f.nombre}` : ""}` : p.label,
      rows: [
        { label: "Sharpe OOS", value: fmtNum(p.sharpe), color: p.color },
        { label: "CAGR", value: fmtPct(f?.cagr ?? r?.cagr) },
        { label: "Volatilidad", value: fmtPct(p.vol) },
        { label: "Max drawdown", value: fmtPct(f?.max_drawdown ?? r?.max_drawdown) },
        ...(f ? [
          { label: "CVaR95 1d", value: fmtPct(f.cvar95_hist_1d, 2) },
          { label: "Peso en moderado (corte)", value: fmtPct(f.peso_moderado) },
          { label: "ΔSharpe vs moderado", value: fmtSigned(f.d_sharpe_moderado) },
        ] : [
          { label: "Turnover anual (una vía)", value: `${fmtNum(r?.turnover_anual)}×` },
        ]),
      ],
    });
  }, () => { setTip(null); setHover(null); });

  if (!puntos.length) return <EmptyState>Sin activos con Sharpe/vol para graficar.</EmptyState>;

  const etiquetados = new Set<string>([
    ...filas.slice(0, 2).map((f) => f.ticker),
  ]);
  const refLinea = (r: ContrasteReferencia | undefined, color: string,
                    dash: string, key: string) =>
    r && isNum(r.vol) && isNum(r.sharpe) ? (
      <g key={key} aria-hidden="true">
        <line x1={x(r.vol)} x2={x(r.vol)} y1={0} y2={ih}
          stroke={color} strokeWidth={1} strokeDasharray={dash} opacity={0.45} />
        <line x1={0} x2={iw} y1={y(r.sharpe)} y2={y(r.sharpe)}
          stroke={color} strokeWidth={1} strokeDasharray={dash} opacity={0.45} />
      </g>
    ) : null;

  return (
    <ChartFrame
      title="Activo solo vs portafolio: volatilidad contra Sharpe (ventana OOS)"
      subtitle="Cada punto es un activo al 100% buy&hold. Las líneas punteadas marcan el moderado (azul) y 1/N (grafito): a la derecha de la vertical eres más volátil que el portafolio; bajo la horizontal, menos eficiente."
      footnote="SPY aparece dos veces en el mismo sitio: como activo del universo y como referencia SPY buy&hold (círculo punteado) — coinciden porque es el mismo cálculo. Turnover del activo = 0 por construcción y sin costo de compra inicial; moderado y 1/N pagan 10 bps por rebalanceo."
      legend={
        <Legend items={[
          { id: "etf", label: "ETF solo", color: C.accent },
          { id: "accion", label: "Acción sola", color: C.market },
          { id: "mod", label: "Perfil moderado", color: C.accent },
          { id: "1n", label: "1/N", color: C.benchmark },
          { id: "spy", label: "SPY buy&hold", color: C.market, dashed: true },
        ]} />
      }
    >
      <div className="chart-body" ref={ref}>
        <svg height={height} ref={svgRef} {...pointer} role="img"
          aria-label="Dispersión volatilidad contra Sharpe por activo, con referencias moderado, 1/N y SPY">
          <g transform={`translate(${m.l},${m.t})`}>
            <GridY scale={y} width={iw} formatTick={(v) => fmtNum(v, 1)} />
            {x.ticks(6).map((v, i) => (
              <text key={i} x={x(v)} y={ih + 18} textAnchor="middle"
                style={{ fontFamily: "var(--font-mono)", fontSize: 10.5, fill: C.metadata }}>
                {fmtPct(v, 0)}
              </text>
            ))}
            <line x1={0} x2={iw} y1={ih} y2={ih} stroke={C.hairline} />
            <text className="axis-label" x={iw} y={ih + 38} textAnchor="end">
              Volatilidad anualizada (ventana OOS)
            </text>
            {refLinea(mod, C.accent, "5 4", "lineas-moderado")}
            {refLinea(ew, C.benchmark, "2 4", "lineas-1n")}
            {puntos.filter((p) => !p.esRef).map((p) => (
              <circle key={p.id} cx={x(p.vol)} cy={y(p.sharpe)}
                r={hover === p.id ? 6.5 : 4.2}
                fill={p.color}
                fillOpacity={hover && hover !== p.id ? 0.22 : 0.78}
                stroke="#fff" strokeWidth={1}
                style={{ transition: "r 150ms cubic-bezier(0.23,1,0.32,1), fill-opacity 150ms" }} />
            ))}
            {puntos.filter((p) => p.esRef).map((p) => (
              <g key={p.id}>
                <circle cx={x(p.vol)} cy={y(p.sharpe)}
                  r={hover === p.id ? 9 : 7.5}
                  fill={p.id === "ref-spy" ? "none" : p.color}
                  stroke={p.id === "ref-spy" ? p.color : "#fff"}
                  strokeWidth={p.id === "ref-spy" ? 1.8 : 1.4}
                  strokeDasharray={p.id === "ref-spy" ? "3.5 2.5" : undefined}
                  style={{ transition: "r 150ms cubic-bezier(0.23,1,0.32,1)" }} />
                <text className="direct-label" x={x(p.vol) + 11}
                  y={y(p.sharpe) + 4} fill={p.color}>
                  {p.id === "ref-moderado" ? "Moderado"
                    : p.id === "ref-1n" ? "1/N" : "SPY"}
                </text>
              </g>
            ))}
            {puntos.filter((p) => !p.esRef && etiquetados.has(p.id))
              .map((p) => (
                <text key={`lbl-${p.id}`} className="direct-label"
                  x={x(p.vol) + 8} y={y(p.sharpe) - 6} fill={p.color}>
                  {p.id}
                </text>
              ))}
          </g>
        </svg>
        <ChartTooltip tip={tip} containerWidth={width} />
      </div>
    </ChartFrame>
  );
}
