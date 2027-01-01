"use client";
// Human-in-the-loop (fase D): notas y views humanas separadas del
// cuantitativo. Almacenamiento híbrido aprobado: localStorage en este
// navegador + export/import JSON + commit opcional a human/notes.json.
// Sin credenciales (GitHub Pages estático). v1 informativo: NUNCA
// modifica pesos; el pipeline no lee este namespace.
import { useEffect, useMemo, useRef, useState } from "react";
import { Accordion, DataTable } from "./ui";
import { InlineMath } from "./math";
import { num, pct } from "../lib/format";

export interface HumanNote {
  id: string; ticker: string; created_at: string; updated_at: string;
  thesis: string; catalysts: string; risks: string; regulatory: string;
  fundamental_outlook: string; business_quality: string; moat: string;
  events: string; unmodeled_risks: string;
  conviction: number | null; horizon_months: number | null;
  review_date: string;
  qualitative: Record<string, number | null>;
  history: { ts: string; field: string; old: unknown; new: unknown }[];
}
export interface HumanView {
  id: string; assets: string[]; direction: "larga" | "corta" | "relativa";
  magnitude_annual: number | null; horizon_months: number | null;
  confidence: number | null; // c en (0,1)
  probability_up: number | null; // para Brier, opcional
  rationale: string; created_at: string; expires_at: string;
  version_of: string | null; // views inmutables: corregir = nueva versión
}
export interface HumanStore {
  schema_version: 1; exported_at?: string;
  notes: HumanNote[]; views: HumanView[];
}

const KEY = "quant-portfolio:human:v1";
export const QUAL_DIMS: [string, string][] = [
  ["fundamental", "Fundamental outlook"],
  ["competitive", "Competitive position"],
  ["management", "Management quality"],
  ["valuation", "Valuation"],
  ["macro", "Macro outlook"],
  ["event_risk", "Event risk"],
  ["liquidity", "Liquidity concerns"],
];

function loadStore(): HumanStore {
  try {
    const raw = localStorage.getItem(KEY);
    if (raw) {
      const parsed = JSON.parse(raw) as HumanStore;
      if (parsed.schema_version === 1) return parsed;
    }
  } catch { /* almacenamiento no disponible: sesión vacía */ }
  return { schema_version: 1, notes: [], views: [] };
}

const uid = () =>
  `${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 8)}`;

/** Ω de view desde confianza: metodología documentada y calibrable.
 *  Ω = (σ_activo/√horizonte_años)² · (1−c)/c, c∈(0,1).
 *  c→1: Ω→0 (view dogmática); c=0.5: Ω = varianza anual del activo
 *  escalada por horizonte; c→0: Ω→∞ (view ignorada por BL).
 *  No es equivalencia arbitraria oculta: se muestra antes de registrar
 *  y la evaluación retrospectiva calibra c contra aciertos reales. */
export function viewOmega(
  sigmaActivo: number | null, horizonMonths: number | null,
  confidence: number | null,
): number | null {
  if (!sigmaActivo || !horizonMonths || !confidence ||
      confidence <= 0 || confidence >= 1) return null;
  const anos = horizonMonths / 12;
  return (sigmaActivo / Math.sqrt(anos)) ** 2 *
    ((1 - confidence) / confidence);
}

export function HumanPanel({ ticker, sigmaActivo, muCuantitativo, precioActual }: {
  ticker: string; sigmaActivo: number | null;
  muCuantitativo: number | null; precioActual: number | null;
}) {
  const [store, setStore] = useState<HumanStore>(
    { schema_version: 1, notes: [], views: [] });
  const [msg, setMsg] = useState("");
  const fileRef = useRef<HTMLInputElement>(null);
  useEffect(() => { setStore(loadStore()); }, []);
  const persist = (next: HumanStore) => {
    setStore(next);
    try { localStorage.setItem(KEY, JSON.stringify(next)); } catch {
      setMsg("localStorage no disponible en este navegador; exporta el JSON.");
    }
  };
  const note = store.notes.find((n) => n.ticker === ticker);
  const views = store.views.filter((v) => v.assets.includes(ticker));
  const [draft, setDraft] = useState<Partial<HumanNote>>({});
  useEffect(() => { setDraft(note ?? {}); }, [ticker, note?.id]); // eslint-disable-line
  const [viewDraft, setViewDraft] = useState({
    direction: "larga" as HumanView["direction"],
    magnitude: "", horizon: "12", confidence: "0.6",
    probability: "", rationale: "", expires: "",
  });

  const guardarNota = () => {
    const now = new Date().toISOString();
    const base: HumanNote = note ?? {
      id: uid(), ticker, created_at: now, updated_at: now,
      thesis: "", catalysts: "", risks: "", regulatory: "",
      fundamental_outlook: "", business_quality: "", moat: "",
      events: "", unmodeled_risks: "", conviction: null,
      horizon_months: null, review_date: "", qualitative: {},
      history: [],
    };
    const merged: HumanNote = { ...base, ...draft, ticker,
      updated_at: now, qualitative: draft.qualitative ?? base.qualitative };
    const cambios = (Object.keys(draft) as (keyof HumanNote)[])
      .filter((k) => JSON.stringify(draft[k]) !==
        JSON.stringify(base[k]))
      .map((k) => ({ ts: now, field: String(k),
                     old: base[k] ?? null, new: draft[k] ?? null }));
    merged.history = [...base.history, ...cambios];
    persist({ ...store,
      notes: [...store.notes.filter((n) => n.ticker !== ticker), merged] });
    setMsg(`Nota de ${ticker} guardada en este navegador (${cambios.length} campos, historial ${merged.history.length}). No modifica pesos.`);
  };

  const registrarView = () => {
    const now = new Date().toISOString();
    const v: HumanView = {
      id: uid(), assets: [ticker], direction: viewDraft.direction,
      magnitude_annual: viewDraft.magnitude === "" ? null
        : Number(viewDraft.magnitude) / 100,
      horizon_months: Number(viewDraft.horizon) || null,
      confidence: Number(viewDraft.confidence) || null,
      probability_up: viewDraft.probability === "" ? null
        : Number(viewDraft.probability) / 100,
      rationale: viewDraft.rationale, created_at: now,
      expires_at: viewDraft.expires, version_of: null,
    };
    persist({ ...store, views: [...store.views, v] });
    setMsg(`View registrada con timestamp inmutable ${now}. Corregirla exige una nueva versión enlazada; no entra al optimizador en v1.`);
  };

  const exportar = () => {
    const blob = new Blob([JSON.stringify(
      { ...store, exported_at: new Date().toISOString() }, null, 1)],
      { type: "application/json" });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = "human-notes.json";
    a.click();
    URL.revokeObjectURL(a.href);
    setMsg("Exportado human-notes.json. Para historial auditable: commitearlo como human/notes.json en el repo (manual o con aprobación).");
  };
  const importar = (file: File) => {
    file.text().then((txt) => {
      try {
        const parsed = JSON.parse(txt) as HumanStore;
        if (parsed.schema_version !== 1 || !Array.isArray(parsed.notes)) {
          setMsg("Archivo no válido: se espera schema_version 1 con notes/views.");
          return;
        }
        persist({ schema_version: 1, notes: parsed.notes,
                  views: parsed.views ?? [] });
        setMsg(`Importadas ${parsed.notes.length} notas y ${(parsed.views ?? []).length} views.`);
      } catch { setMsg("No se pudo parsear el JSON importado."); }
    });
  };

  const omega = viewOmega(sigmaActivo, Number(viewDraft.horizon) || null,
    Number(viewDraft.confidence) || null);
  const campo = (label: string, key: keyof HumanNote, rows = 2) => (
    <label className="human-field">
      <span>{label}</span>
      <textarea rows={rows}
        value={String(draft[key] ?? "")}
        onChange={(e) => setDraft({ ...draft, [key]: e.target.value })} />
    </label>
  );

  return (
    <div className="human-panel">
      <p className="body">
        <strong>Criterio humano, separado del cuantitativo.</strong> Captura en
        localStorage de este navegador, export/import JSON y commit opcional a{" "}
        <span className="mono">human/notes.json</span> para historial auditable.
        Sin credenciales en el frontend. En v1 es informativo:{" "}
        <strong>no modifica pesos</strong> y el pipeline nunca lee estas notas.
      </p>
      <div className="control-row">
        <button type="button" className="icon-btn" onClick={exportar}>
          Exportar JSON</button>
        <button type="button" className="icon-btn"
          onClick={() => fileRef.current?.click()}>Importar JSON</button>
        <input ref={fileRef} type="file" accept="application/json" hidden
          aria-label="Importar notas humanas JSON"
          onChange={(e) => e.target.files?.[0] && importar(e.target.files[0])} />
        <span className="note">{store.notes.length} notas · {store.views.length} views en este navegador</span>
      </div>
      {msg && <p className="note" role="status">{msg}</p>}

      <h3 className="subhead">Research Notes · {ticker}</h3>
      <div className="human-grid">
        {campo("Tesis de inversión", "thesis", 3)}
        {campo("Catalizadores", "catalysts")}
        {campo("Riesgos específicos", "risks")}
        {campo("Cambios regulatorios", "regulatory")}
        {campo("Perspectiva fundamental", "fundamental_outlook")}
        {campo("Calidad del negocio", "business_quality")}
        {campo("Ventajas competitivas (moat)", "moat")}
        {campo("Eventos relevantes", "events")}
        {campo("Riesgos no capturados por los modelos", "unmodeled_risks")}
      </div>
      <div className="human-grid">
        <label className="human-field"><span>Convicción personal (1–5)</span>
          <input type="number" min={1} max={5} step={1}
            value={draft.conviction ?? ""}
            onChange={(e) => setDraft({ ...draft,
              conviction: e.target.value === "" ? null : Number(e.target.value) })} />
        </label>
        <label className="human-field"><span>Horizonte (meses)</span>
          <input type="number" min={1}
            value={draft.horizon_months ?? ""}
            onChange={(e) => setDraft({ ...draft,
              horizon_months: e.target.value === "" ? null : Number(e.target.value) })} />
        </label>
        <label className="human-field"><span>Fecha de revisión</span>
          <input type="date" value={draft.review_date ?? ""}
            onChange={(e) => setDraft({ ...draft, review_date: e.target.value })} />
        </label>
      </div>
      <div className="human-grid">
        {QUAL_DIMS.map(([key, label]) => (
          <label className="human-field" key={key}>
            <span>{label} (1–5)</span>
            <input type="number" min={1} max={5} step={1}
              value={draft.qualitative?.[key] ?? ""}
              onChange={(e) => setDraft({ ...draft, qualitative: {
                ...(draft.qualitative ?? {}),
                [key]: e.target.value === "" ? null : Number(e.target.value),
              } })} />
          </label>
        ))}
      </div>
      <div className="control-row">
        <button type="button" className="icon-btn" onClick={guardarNota}>
          Guardar nota de {ticker}</button>
        {note && <span className="note">
          Creada {note.created_at.slice(0, 10)} · actualizada{" "}
          {note.updated_at.slice(0, 10)} · historial {note.history.length} cambios
        </span>}
      </div>

      <Accordion title="Comparación A / B / C y views Black-Litterman (diseño)">
        <p><strong>A. Puramente cuantitativa:</strong> μ anchor8{" "}
          <span className="mono">{pct(muCuantitativo, 1)}</span>, pesos del
          optimizador. <strong>B. Cuantitativa + humana:</strong> esta nota y
          views registradas, solo informativas en v1.{" "}
          <strong>C. Humana sin optimizador:</strong> tu tesis/convicción tal
          cual. Ninguna sobrescribe a la otra automáticamente.</p>
        <p>View futura como input BL explícito: P fila sobre el activo,
          Q = magnitud anual declarada, Ω desde confianza con metodología
          documentada <InlineMath tex={String.raw`\Omega=\left(\frac{\sigma}{\sqrt{\text{horizonte}}}\right)^2\cdot\frac{1-c}{c}`} label="Omega desde confianza" />.
          Con σ del activo{" "}
          <span className="mono">{pct(sigmaActivo, 1)}</span>, horizonte{" "}
          {viewDraft.horizon} meses y c={viewDraft.confidence}: Ω ={" "}
          <span className="mono">{omega == null ? "—" : num(omega, 4)}</span>{" "}
          (σ de view ≈ {omega == null ? "—" : pct(Math.sqrt(omega), 1)}).
          Sensibilidad visible antes de registrar; calibración posterior
          contra aciertos reales, nunca equivalencia arbitraria oculta.</p>
        <div className="human-grid">
          <label className="human-field"><span>Dirección</span>
            <select value={viewDraft.direction}
              onChange={(e) => setViewDraft({ ...viewDraft,
                direction: e.target.value as HumanView["direction"] })}>
              <option value="larga">Larga</option>
              <option value="corta">Corta</option>
              <option value="relativa">Relativa</option>
            </select></label>
          <label className="human-field"><span>Magnitud Q (% anual)</span>
            <input type="number" step="0.5" value={viewDraft.magnitude}
              onChange={(e) => setViewDraft({ ...viewDraft, magnitude: e.target.value })} /></label>
          <label className="human-field"><span>Horizonte (meses)</span>
            <input type="number" min={1} value={viewDraft.horizon}
              onChange={(e) => setViewDraft({ ...viewDraft, horizon: e.target.value })} /></label>
          <label className="human-field"><span>Confianza c (0–1)</span>
            <input type="number" min={0.01} max={0.99} step={0.05}
              value={viewDraft.confidence}
              onChange={(e) => setViewDraft({ ...viewDraft, confidence: e.target.value })} /></label>
          <label className="human-field"><span>Prob. de subida % (Brier, opcional)</span>
            <input type="number" min={0} max={100} value={viewDraft.probability}
              onChange={(e) => setViewDraft({ ...viewDraft, probability: e.target.value })} /></label>
          <label className="human-field"><span>Expiración</span>
            <input type="date" value={viewDraft.expires}
              onChange={(e) => setViewDraft({ ...viewDraft, expires: e.target.value })} /></label>
        </div>
        <label className="human-field"><span>Justificación</span>
          <textarea rows={2} value={viewDraft.rationale}
            onChange={(e) => setViewDraft({ ...viewDraft, rationale: e.target.value })} />
        </label>
        <div className="control-row">
          <button type="button" className="icon-btn" onClick={registrarView}>
            Registrar view (timestamp inmutable)</button>
          <span className="note">Precio de referencia al registrar: {num(precioActual, 2)}</span>
        </div>
        {views.length > 0 && (
          <DataTable
            columns={[
              { key: "fecha", label: "Creada", value: (v) => v.created_at,
                render: (v) => v.created_at.slice(0, 10) },
              { key: "dir", label: "Dirección", value: (v) => v.direction },
              { key: "q", label: "Q anual", value: (v) => v.magnitude_annual,
                render: (v) => pct(v.magnitude_annual, 1) },
              { key: "c", label: "Confianza", value: (v) => v.confidence,
                render: (v) => num(v.confidence, 2) },
              { key: "exp", label: "Expira", value: (v) => v.expires_at },
              { key: "just", label: "Justificación", value: (v) => v.rationale },
            ]}
            rows={views} rowKey={(v) => v.id} />
        )}
      </Accordion>

      <Accordion title="Evaluación retrospectiva del criterio humano">
        <p>Al expirar cada view se evaluará, solo con información posterior
          a su timestamp inmutable: retorno realizado vs Q (error de
          estimación), hit rate direccional, Brier Score si declaraste
          probabilidad, calibración por bucket de confianza, diferencia
          contra el baseline cuantitativo en la misma ventana y efecto en
          portafolio solo si la view se aplicó en simulación registrada.
          Hoy hay {store.views.length} views registradas; sin views
          expiradas no hay evaluación que mostrar y no se inventa ninguna.
          Prohibido evaluar con información no disponible al formularla.</p>
        <RetroResumen views={store.views} />
      </Accordion>
    </div>
  );
}

function RetroResumen({ views }: { views: HumanView[] }) {
  const resumen = useMemo(() => {
    const hoy = new Date().toISOString().slice(0, 10);
    const expiradas = views.filter((v) => v.expires_at && v.expires_at < hoy);
    return { total: views.length, expiradas: expiradas.length,
             vigentes: views.length - expiradas.length };
  }, [views]);
  return (
    <p className="note">
      Views totales {resumen.total} · vigentes {resumen.vigentes} ·
      expiradas pendientes de evaluación con datos del pipeline{" "}
      {resumen.expiradas}. La evaluación numérica requiere precios
      posteriores del pipeline; este panel estático no los calcula en
      runtime ni inventa retornos realizados.
    </p>
  );
}
