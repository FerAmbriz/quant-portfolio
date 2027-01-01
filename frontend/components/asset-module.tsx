"use client";
// 08 Asset-Level Research: ficha individual por activo con pestañas.
// Datos: assets.json (carga diferida). Nada inventado: lo no
// disponible se rotula; proxies factoriales nunca como FF formal.
import { useEffect, useMemo, useState } from "react";
import { DataTable, Segmented } from "./ui";
import { AlgoFichas, VarTip } from "./explain";
import { HumanPanel } from "./human";
import {
  CounterfactualChart, FactorForest, HBars, MuDecomposition,
  MultiLine, RiskProfile,
} from "./charts/asset";
import { C, EmptyState, fmtNum, fmtPct } from "./charts/infra";
import { etiqueta } from "../lib/data";
import { int, num, pct, usd } from "../lib/format";
import { loadAssets, type AssetsData, type FichaActivo } from "../lib/assets";

type Tab = "resumen" | "retorno" | "riesgo" | "factores" | "temporal"
  | "posicion" | "notas";
const TABS: { value: Tab; label: string }[] = [
  { value: "resumen", label: "Resumen" },
  { value: "retorno", label: "Retorno" },
  { value: "riesgo", label: "Riesgo" },
  { value: "factores", label: "Factores proxy" },
  { value: "temporal", label: "Temporal" },
  { value: "posicion", label: "Posición y contrafactual" },
  { value: "notas", label: "Notas humanas" },
];

function KV({ rows }: { rows: [React.ReactNode, React.ReactNode][] }) {
  return (
    <div className="kv-grid">
      {rows.map(([k, v], i) => (
        <div className="kv" key={i}>
          <div className="kv-label">{k}</div>
          <div className="kv-value">{v}</div>
        </div>
      ))}
    </div>
  );
}

export function AssetModule({ universe }: {
  universe: "etf_clean" | "combined";
}) {
  const [assets, setAssets] = useState<AssetsData | null>(null);
  const [error, setError] = useState(false);
  const [ticker, setTicker] = useState<string>("");
  const [query, setQuery] = useState("");
  const [tab, setTab] = useState<Tab>("resumen");
  const [ventana, setVentana] = useState<"3" | "5" | "10">("10");

  useEffect(() => {
    loadAssets().then((a) => { if (a) setAssets(a); else setError(true); });
  }, []);
  const bloque = assets?.universos?.[universe] ?? null;
  const tickers = useMemo(
    () => bloque ? Object.keys(bloque.activos) : [], [bloque]);
  useEffect(() => {
    if (!bloque) return;
    // enlace directo #activo/KO; si el ticker no está en el universo,
    // fallback al de mayor peso moderado con aviso en el selector
    const hash = window.location.hash.match(/#activo\/([A-Za-z0-9-]+)/);
    const preferido = hash?.[1]?.toUpperCase();
    if (preferido && bloque.activos[preferido]) { setTicker(preferido); return; }
    if (ticker && bloque.activos[ticker]) return;
    const mayor = tickers.slice().sort((a, b) =>
      (bloque.activos[b].posicion.peso_moderado ?? 0) -
      (bloque.activos[a].posicion.peso_moderado ?? 0))[0];
    if (mayor) setTicker(mayor);
  }, [bloque, tickers]); // eslint-disable-line react-hooks/exhaustive-deps

  if (error) return <EmptyState>No se pudo cargar assets.json: la ficha degrada sin romper el resto.</EmptyState>;
  if (!assets) return <EmptyState>Cargando fichas por activo (assets.json, carga diferida)…</EmptyState>;
  if (!bloque) return <EmptyState>Este corte no trae fichas para {universe}.</EmptyState>;
  const ficha: FichaActivo | undefined = bloque.activos[ticker];
  const filtrados = tickers.filter((t) => {
    const f = bloque.activos[t];
    const q = query.trim().toLowerCase();
    return !q || `${t} ${f.identidad.nombre ?? ""} ${f.identidad.sector ?? ""} ${f.identidad.clase_activo} ${f.identidad.tipo}`
      .toLowerCase().includes(q);
  });

  return (
    <div>
      <div className="control-row asset-selector">
        <input className="search-input" type="search" value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder="Buscar ticker, nombre, sector o clase…"
          aria-label="Buscar activo" />
        <select className="search-input" value={ticker}
          aria-label="Seleccionar activo"
          onChange={(e) => {
            setTicker(e.target.value);
            window.history.replaceState(null, "", `#activo/${e.target.value}`);
          }}>
          {filtrados.map((t) => {
            const f = bloque.activos[t];
            return (
              <option key={t} value={t}>
                {t} · {f.identidad.nombre ?? "sin nombre"} · {f.identidad.tipo}
                {f.identidad.sector ? ` · ${f.identidad.sector}` : ""}
                {" "}· peso {pct(f.posicion.peso_moderado, 1)}
              </option>
            );
          })}
        </select>
        <span className="note">
          {filtrados.length} de {tickers.length} activos · {universe} ·
          corte {bloque.fecha_corte} · ventana estimación{" "}
          {bloque.ventana_estimacion.desde} → {bloque.ventana_estimacion.hasta}
        </span>
      </div>
      {!ficha ? (
        <EmptyState>Selecciona un activo del universo {universe}.</EmptyState>
      ) : (
        <>
          <div className="asset-head">
            <div>
              <span className="ticker asset-ticker">{ficha.identidad.ticker}</span>
              <span className="asset-name">{ficha.identidad.nombre ?? "Nombre no disponible"}</span>
              <span className="tag off">{ficha.identidad.tipo}</span>
              <span className="tag off">{etiqueta(ficha.identidad.clase_activo)}</span>
              {ficha.identidad.sector &&
                <span className="tag off">{ficha.identidad.sector}</span>}
              <span className="tag candidate">nombre: tabla curada, pendiente tu revisión</span>
            </div>
            <div className="note">
              Precio cierre {num(ficha.identidad.precio_cierre, 2)} al{" "}
              {ficha.identidad.precio_fecha ?? "—"} (corte, no tiempo real) ·
              datos {ficha.identidad.disponibilidad} · industria y market cap:
              no disponibles con Yahoo adjclose, no inventados
            </div>
          </div>
          <div className="control-row">
            <Segmented ariaLabel="Pestaña de la ficha" value={tab}
              onChange={setTab} options={TABS} />
          </div>
          {tab === "resumen" && <Resumen ficha={ficha} />}
          {tab === "retorno" && <Retorno ficha={ficha} />}
          {tab === "riesgo" && <Riesgo ficha={ficha} />}
          {tab === "factores" && (
            <>
              <p className="body"><strong>Proxies, no factores formales.</strong>{" "}
                Regresión sobre promedios de ETFs con errores estándar e IC95.
                Value/size/profitability/investment/quality/carry/macro formales
                requieren fuente externa (decisión pendiente).</p>
              <FactorForest filas={ficha.factores_proxy.filas} />
              <DataTable
                columns={[
                  { key: "f", label: "Factor proxy", value: (r) => etiqueta(r.factor), render: (r) => etiqueta(r.factor) },
                  { key: "coef", label: "Coef.", value: (r) => r.coef, render: (r) => num(r.coef, 3) },
                  { key: "se", label: "Error estándar", value: (r) => r.error_estandar, render: (r) => num(r.error_estandar, 3) },
                  { key: "ic", label: "IC95", value: (r) => r.ic95_lo,
                    render: (r) => `[${num(r.ic95_lo, 2)}, ${num(r.ic95_hi, 2)}]` },
                  { key: "p", label: "p-valor", value: (r) => r.p_valor, render: (r) => num(r.p_valor, 3) },
                  { key: "r2", label: "R²", value: (r) => r.r2, render: (r) => num(r.r2, 2) },
                ]}
                rows={ficha.factores_proxy.filas} rowKey={(r) => r.factor} />
              <AlgoFichas ids={["factores-proxy", "futuro"]} />
            </>
          )}
          {tab === "temporal" && (
            <Temporal assets={assets} bloque={bloque} ticker={ticker}
              ventana={ventana} setVentana={setVentana} />
          )}
          {tab === "posicion" && <Posicion ficha={ficha} />}
          {tab === "notas" && (
            <HumanPanel ticker={ticker}
              sigmaActivo={ficha.riesgo.vol_hist_anual_ventana}
              muCuantitativo={ficha.retorno_esperado.descomposicion_anchor8.mu_esperado_activo}
              precioActual={ficha.identidad.precio_cierre} />
          )}
        </>
      )}
    </div>
  );
}

function Resumen({ ficha }: { ficha: FichaActivo }) {
  const id = ficha.identidad, r = ficha.riesgo, p = ficha.posicion;
  return (
    <>
      <KV rows={[
        ["Precio cierre (corte)", `${num(id.precio_cierre, 2)} · ${id.precio_fecha ?? "—"}`],
        [<VarTip key="adv" id="adv">ADV 21d</VarTip>,
          `${int(id.adv_21d_acciones)} acc. · ${usd(id.adv_21d_usd)}`],
        ["ADV 63d", `${int(id.adv_63d_acciones)} acc. · ${usd(id.adv_63d_usd)}`],
        [<VarTip key="vol" id="vol">Volatilidad histórica</VarTip>, pct(r.vol_hist_anual_ventana, 1)],
        [<VarTip key="beta" id="beta">Beta vs SPY</VarTip>, num(r.beta_spy_ventana, 2)],
        ["Correlación SPY", num(r.corr_spy_ventana, 2)],
        ["Peso moderado (objetivo)", pct(p.peso_moderado, 2)],
        ["Peso máximo (tope)", pct(p.peso_maximo_tope, 0)],
        [<VarTip key="mu" id="mu">μ esperado activo</VarTip>,
          pct(ficha.retorno_esperado.descomposicion_anchor8.mu_esperado_activo, 1)],
        [<VarTip key="cr" id="contrib_riesgo">Contrib. riesgo moderado</VarTip>, pct(r.contrib_riesgo_moderado, 2)],
        ["Observaciones ventana / histórico", `${int(id.obs_ventana)} / ${int(id.obs_historico)}`],
        ["Market cap / industria", "No disponibles (fuente actual)"],
      ]} />
      <p className="note">{p.nota_peso_actual}. Histórico, actual de corte y
        estimado se distinguen en cada pestaña; ninguna cifra fundamental
        inventada.</p>
    </>
  );
}

function Retorno({ ficha }: { ficha: FichaActivo }) {
  const e = ficha.retorno_esperado;
  return (
    <>
      <KV rows={[
        ["Media histórica anual (ventana)", pct(e.media_hist_anual_ventana, 1)],
        ["Retorno geométrico anual histórico", pct(e.retorno_geometrico_anual_historico, 1)],
        [<VarTip key="m12" id="momentum">Momentum 12-1</VarTip>, pct(e.momentum_12_1, 1)],
        ["Momentum 6-1", pct(e.momentum_6_1, 1)],
        ["Momentum 3-1", pct(e.momentum_3_1, 1)],
        ["Shrinkage", `coef. ${num(e.descomposicion_anchor8.shrinkage_coef, 2)} hacia ancla ${pct(e.descomposicion_anchor8.shrinkage_target, 0)}`],
      ]} />
      <MuDecomposition ficha={ficha} />
      <AlgoFichas ids={["mu-anchor8", "priors-clase", "black-litterman", "capm-mu"]} />
    </>
  );
}

function Riesgo({ ficha }: { ficha: FichaActivo }) {
  const r = ficha.riesgo;
  const evt = r.evt_pot_gpd;
  return (
    <>
      <RiskProfile ficha={ficha} />
      <KV rows={[
        [<VarTip key="v95" id="var">VaR95 / CVaR95 1d</VarTip>, `${pct(r.var95_hist_1d, 2)} / ${pct(r.cvar95_hist_1d, 2)}`],
        ["VaR99 / CVaR99 1d", `${pct(r.var99_hist_1d, 2)} / ${pct(r.cvar99_hist_1d, 2)}`],
        [<VarTip key="evt" id="evt">EVT ξ / β</VarTip>,
          `${num(evt.xi_forma as number, 3)} / ${num(evt.beta_escala as number, 4)} (excedencias ${int(evt.n_excedencias as number)})`],
        ["EVT VaR99 / CVaR99 1d",
          `${pct(evt.var99_evt_1d as number, 2)} / ${pct(evt.cvar99_evt_1d as number, 2)}`],
        ["Max drawdown histórico", pct(r.max_drawdown_historico, 1)],
        ["Skew / kurtosis exceso (ventana)", `${num(r.skew_ventana, 2)} / ${num(r.kurtosis_exceso_ventana, 1)}`],
        ["Corr. con portafolio moderado", num(r.corr_portafolio_moderado, 2)],
        ["Contrib. CVaR95 moderado", pct(r.contrib_cvar95_moderado, 2)],
        ["Downside deviation anual", pct(r.downside_dev_anual, 1)],
      ]} />
      <AlgoFichas ids={["var-cvar", "evt", "ewma-garch-vol"]} />
    </>
  );
}

function Temporal({ assets, bloque, ticker, ventana, setVentana }: {
  assets: AssetsData;
  bloque: NonNullable<AssetsData["universos"]["combined"]>;
  ticker: string; ventana: "3" | "5" | "10";
  setVentana: (v: "3" | "5" | "10") => void;
}) {
  const rolling = bloque.rolling;
  const s = rolling.series[ticker] ?? {};
  const n = Number(ventana) * 12;
  const fechas = rolling.fechas.slice(-n);
  const recorta = (v?: (number | null)[]) => (v ?? []).slice(-n);
  const regimen = assets.regimen_mercado;
  return (
    <>
      <div className="control-row">
        <span className="control-label">Ventana visible</span>
        <Segmented ariaLabel="Ventana temporal" value={ventana}
          onChange={setVentana}
          options={[{ value: "3", label: "3 años" },
                    { value: "5", label: "5 años" },
                    { value: "10", label: "10 años" }]} />
        <span className="note">Cada punto mensual usa 252 días previos (causal).</span>
      </div>
      <MultiLine title={`Rolling ${ticker}: retorno 12m, volatilidad y momentum`}
        subtitle="Características temporales del activo; la volatilidad manda en el riesgo, el retorno 12m es pasado, no pronóstico."
        footnote="Series mensuales en assets.json; ventana de cálculo 252 días."
        fechas={fechas} fmt={(v) => fmtPct(v, 0)}
        series={[
          { id: "ret", label: "Retorno 12m", color: C.accent, values: recorta(s.retorno_12m) },
          { id: "vol", label: "Vol anual rolling", color: C.risk, values: recorta(s.vol_anual) },
          { id: "mom", label: "Momentum 12-1", color: C.teal, dashed: true, values: recorta(s.momentum_12_1) },
        ]} />
      <MultiLine title={`Rolling ${ticker}: beta, correlación SPY y drawdown`}
        subtitle="Estabilidad de la exposición al mercado y profundidad de caída desde máximo histórico."
        footnote="Beta/corr rolling 252d; drawdown desde máximo hasta cada fecha (solo pasado)."
        fechas={fechas} fmt={(v) => fmtNum(v, 2)}
        series={[
          { id: "beta", label: "Beta SPY", color: C.accent, values: recorta(s.beta_spy) },
          { id: "corr", label: "Corr SPY", color: C.market, dashed: true, values: recorta(s.corr_spy) },
          { id: "dd", label: "Drawdown", color: C.risk, values: recorta(s.drawdown) },
        ]} />
      <MultiLine title={`Rolling ${ticker}: autocorrelación, skew y kurtosis`}
        subtitle="Forma de la distribución en ventana móvil: dependencia serial y colas cambiantes."
        footnote="Autocorrelación lag 1 diaria dentro de la ventana 252d."
        fechas={fechas} fmt={(v) => fmtNum(v, 1)}
        series={[
          { id: "ac", label: "Autocorr lag1", color: C.teal, values: recorta(s.autocorr_lag1) },
          { id: "sk", label: "Skew", color: C.plum, values: recorta(s.skew) },
          { id: "ku", label: "Kurtosis exceso", color: C.bronze, values: recorta(s.kurtosis_exceso) },
        ]} />
      {regimen && (
        <MultiLine title="Contexto de régimen de mercado (HMM filtrado)"
          subtitle="Probabilidades de calma/transición/estrés del mercado — contexto para la ficha, no régimen del activo."
          footnote={regimen.nota}
          fechas={regimen.fechas.slice(-n)} fmt={(v) => fmtPct(v, 0)}
          series={[
            { id: "calma", label: "P(calma)", color: C.positive, values: regimen.p_calma.slice(-n) },
            { id: "trans", label: "P(transición)", color: C.alert, values: regimen.p_transicion.slice(-n) },
            { id: "estres", label: "P(estrés)", color: C.risk, values: regimen.p_estres.slice(-n) },
          ]} />
      )}
      <AlgoFichas ids={["hmm"]} />
    </>
  );
}

function Posicion({ ficha }: { ficha: FichaActivo }) {
  const p = ficha.posicion;
  return (
    <>
      <KV rows={[
        ["Peso óptimo moderado", pct(p.peso_moderado, 2)],
        ["Peso mínimo / si se mantiene", `${pct(p.peso_minimo, 0)} / ${pct(p.peso_minimo_si_se_mantiene, 0)}`],
        ["Peso máximo (tope)", pct(p.peso_maximo_tope, 0)],
        ["Contrib. retorno esperado (w·μ)", pct(p.contrib_retorno_esperado, 2)],
        ["Contrib. riesgo conservador/moderado/agresivo",
          ["conservador", "moderado", "agresivo"]
            .map((k) => pct(p.contrib_riesgo_por_perfil[k], 1)).join(" / ")],
        ["Contrib. CVaR95 moderado", pct(ficha.riesgo.contrib_cvar95_moderado, 2)],
      ]} />
      <HBars title="Peso del activo por estrategia"
        subtitle="Dónde lo pone cada optimizador/perfil en el corte; dispersión = sensibilidad al objetivo."
        footnote="Pesos objetivo del corte; no hay cartera real registrada."
        fmt={(v) => fmtPct(v, 1)}
        rows={Object.entries(p.pesos_por_estrategia)
          .sort((a, b) => (b[1] ?? 0) - (a[1] ?? 0))
          .map(([k, v]) => ({ label: etiqueta(k), value: v, color: C.accent }))} />
      <HBars title="Vecindario de correlación (top-10)"
        subtitle="Correlaciones más fuertes en la ventana: la red completa se degrada a vecindario legible."
        footnote="Correlación muestral ventana de estimación; correlación alta con posiciones grandes = diversificación aparente."
        fmt={(v) => fmtNum(v, 2)}
        rows={p.correlaciones_top.map((c) => ({
          label: c.ticker, value: c.corr,
          color: (c.corr ?? 0) >= 0 ? C.accent : C.risk }))} />
      <h3 className="subhead">Contrafactual: retirar {ficha.identidad.ticker}</h3>
      <p className="body">Eliminación directa renormalizada contra
        reoptimización sin el activo, mismos μ/Σ/topes in-sample. Distingue
        el efecto mecánico del efecto de reoptimizar. Turnover del cambio:
        directo {pct(ficha.contrafactual.eliminacion_directa.turnover_cambio_una_via, 1)},
        reoptimizado {pct(ficha.contrafactual.reoptimizado_sin_activo.turnover_cambio_una_via, 1)} (una vía).</p>
      <CounterfactualChart ficha={ficha} />
      <AlgoFichas ids={["contrafactual", "utilidad"]} />
    </>
  );
}
