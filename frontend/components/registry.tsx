"use client";
// 09 Experiment Registry navegable + 02 Statistical Estimation
// (correlación/espectro/pronóstico de vol desde assets.json diferido).
import { useEffect, useMemo, useState } from "react";
import { DataTable, Segmented } from "./ui";
import { AlgoFichas, VarTip } from "./explain";
import {
  CorrelationHeatmap, SpectralChart, VolForecastChart,
} from "./charts/asset";
import { EmptyState } from "./charts/infra";
import { etiqueta, type Num } from "../lib/data";
import { int, num, pct } from "../lib/format";
import { loadAssets, type AssetsData } from "../lib/assets";

export interface RegistroEntrada {
  id: string; fecha: string; fuente: string; origen: string;
  etapa: string; estrategia: string; universo: string; ventana: string;
  estado: string; semilla: Num; nota: string;
  hiperparams: Record<string, unknown>;
  metricas: Record<string, Num>; git_sha: string | null;
}

export function RegistrySection({ entradas, resumen }: {
  entradas: RegistroEntrada[];
  resumen?: { n_entradas?: Num; n_ensayos?: Num; regla_conteo?: string } | null;
}) {
  const [estado, setEstado] = useState<"todos" | "success" | "failed" | "discarded">("todos");
  const [origen, setOrigen] = useState("todos");
  const origenes = useMemo(
    () => [...new Set(entradas.map((e) => e.origen))].sort(), [entradas]);
  const visibles = entradas.filter((e) =>
    (estado === "todos" || e.estado === estado) &&
    (origen === "todos" || e.origen === origen));
  if (!entradas.length)
    return <EmptyState>Este latest.json no trae entradas del registro.</EmptyState>;
  return (
    <div>
      <p className="body">
        <strong>{int(resumen?.n_entradas)} entradas, {int(resumen?.n_ensayos)}{" "}
        ensayos distintos</strong> (cota inferior). {resumen?.regla_conteo}.
        Fallidos y descartados visibles: omitirlos inflaría el{" "}
        <VarTip id="dsr">DSR</VarTip>.
      </p>
      <div className="control-row">
        <Segmented ariaLabel="Estado del ensayo" value={estado}
          onChange={setEstado}
          options={[
            { value: "todos", label: "Todos" },
            { value: "success", label: "Success" },
            { value: "failed", label: "Failed" },
            { value: "discarded", label: "Discarded" },
          ]} />
        <select className="search-input" value={origen}
          aria-label="Origen del ensayo"
          onChange={(e) => setOrigen(e.target.value)}>
          <option value="todos">Todos los orígenes</option>
          {origenes.map((o) => <option key={o} value={o}>{o}</option>)}
        </select>
        <span className="note">{visibles.length} entradas visibles</span>
      </div>
      <DataTable
        columns={[
          { key: "fecha", label: "Fecha", value: (e) => e.fecha },
          { key: "origen", label: "Origen / etapa", value: (e) => `${e.origen} ${e.etapa}`,
            render: (e) => `${e.origen} · ${e.etapa}` },
          { key: "estrategia", label: "Estrategia", value: (e) => etiqueta(e.estrategia),
            render: (e) => etiqueta(e.estrategia) },
          { key: "universo", label: "Universo", value: (e) => e.universo },
          { key: "ventana", label: "Ventana", value: (e) => e.ventana },
          { key: "estado", label: "Estado", value: (e) => e.estado,
            render: (e) => (
              <span className={`tag ${e.estado === "success" ? "adopted"
                : e.estado === "failed" ? "candidate" : "off"}`}>{e.estado}</span>) },
          { key: "sharpe", label: "Sharpe", value: (e) => e.metricas?.sharpe,
            render: (e) => num(e.metricas?.sharpe, 3) },
          { key: "turn", label: "Turnover", value: (e) => e.metricas?.turnover_anual_una_via,
            render: (e) => num(e.metricas?.turnover_anual_una_via, 3) },
          { key: "fuente", label: "Fuente", value: (e) => e.fuente },
          { key: "nota", label: "Nota", value: (e) => e.nota,
            render: (e) => <span className="note-cell">{e.nota}</span> },
        ]}
        rows={visibles} rowKey={(e) => e.id}
        searchable={(e) => `${e.estrategia} ${e.origen} ${e.etapa} ${e.universo} ${e.estado} ${e.nota}`}
        searchPlaceholder="Buscar ensayo, etapa o nota…"
        maxHeight={560} />
      <AlgoFichas ids={["registro", "dsr", "pbo-cpcv"]} />
    </div>
  );
}

export function EstimationSection({ universe }: {
  universe: "etf_clean" | "combined";
}) {
  const [assets, setAssets] = useState<AssetsData | null>(null);
  useEffect(() => { loadAssets().then(setAssets); }, []);
  const bloque = assets?.universos?.[universe] ?? null;
  return (
    <div>
      <p className="body">
        <strong>μ activo:</strong> anchor8 (media 5a encogida 70% a 8% +
        tilt momentum). <strong>Σ activa:</strong> Ledoit-Wolf. Priors por
        clase, Black-Litterman, Marchenko-Pastur y EWMA/GARCH-denoised están
        implementados y apagados por ablación. La ficha por activo (08)
        muestra la descomposición y los estimadores alternativos sin sumarlos.
      </p>
      {!assets ? <EmptyState>Cargando diagnósticos de estimación…</EmptyState>
        : !bloque ? <EmptyState>Sin diagnósticos para {universe} en este corte.</EmptyState>
        : (
          <>
            <CorrelationHeatmap bloque={bloque} />
            <div className="two-col">
              <SpectralChart bloque={bloque} />
              <VolForecastChart bloque={bloque} />
            </div>
          </>
        )}
      <AlgoFichas ids={["mu-anchor8", "ledoit-wolf", "mp-denoising",
        "ewma-garch-vol", "pca-factores", "priors-clase",
        "black-litterman", "ranking-ic"]} />
    </div>
  );
}
