"use client";
// Controles con física Emil Kowalski: 150-240ms, cubic-bezier(0.23,1,0.32,1),
// interrumpibles, active:scale(0.98). Sin teatro.
import {
  useLayoutEffect, useMemo, useRef, useState, type ReactNode,
} from "react";

export function Segmented<T extends string>({
  options, value, onChange, ariaLabel,
}: {
  options: { value: T; label: string }[];
  value: T; onChange: (v: T) => void; ariaLabel: string;
}) {
  const wrapRef = useRef<HTMLDivElement>(null);
  const btnRefs = useRef<(HTMLButtonElement | null)[]>([]);
  const [thumb, setThumb] = useState({ x: 3, w: 0 });
  const idx = Math.max(0, options.findIndex((o) => o.value === value));
  useLayoutEffect(() => {
    const btn = btnRefs.current[idx];
    const wrap = wrapRef.current;
    if (!btn || !wrap) return;
    const measure = () =>
      setThumb({ x: btn.offsetLeft, w: btn.offsetWidth });
    measure();
    const ro = new ResizeObserver(measure);
    ro.observe(wrap);
    return () => ro.disconnect();
  }, [idx, options.length]);
  return (
    <div className="segmented" role="group" aria-label={ariaLabel} ref={wrapRef}>
      <span
        className="seg-thumb" aria-hidden="true"
        style={{ transform: `translateX(${thumb.x}px)`, width: thumb.w }}
      />
      {options.map((o, i) => (
        <button
          key={o.value} type="button"
          ref={(el) => { btnRefs.current[i] = el; }}
          aria-pressed={o.value === value}
          onClick={() => onChange(o.value)}
        >
          {o.label}
        </button>
      ))}
    </div>
  );
}

export function Accordion({
  title, children, defaultOpen = false,
}: { title: string; children: ReactNode; defaultOpen?: boolean }) {
  const [open, setOpen] = useState(defaultOpen);
  return (
    <div className={`accordion${open ? " open" : ""}`}>
      <button type="button" aria-expanded={open} onClick={() => setOpen(!open)}>
        <span aria-hidden="true">∑</span> {title}
        <svg className="chev" width="16" height="16" viewBox="0 0 16 16" aria-hidden="true">
          <path d="M4 6l4 4 4-4" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" />
        </svg>
      </button>
      <div className="accordion-body">
        <div className="accordion-inner">
          <div className="accordion-content">{children}</div>
        </div>
      </div>
    </div>
  );
}

function useCopied(): [boolean, (text: string) => void] {
  const [copied, setCopied] = useState(false);
  const timer = useRef<ReturnType<typeof setTimeout> | null>(null);
  const copy = (text: string) => {
    const done = () => {
      setCopied(true);
      if (timer.current) clearTimeout(timer.current);
      timer.current = setTimeout(() => setCopied(false), 1500);
    };
    if (navigator.clipboard?.writeText) {
      navigator.clipboard.writeText(text).then(done).catch(done);
    } else done();
  };
  return [copied, copy];
}

export function CopyButton({ text, label = "Copiar" }: { text: string; label?: string }) {
  const [copied, copy] = useCopied();
  return (
    <button
      type="button" className={`icon-btn copy-btn${copied ? " copied" : ""}`}
      onClick={() => copy(text)} aria-live="polite"
    >
      {copied ? "✓ Copiado" : label}
    </button>
  );
}

export function AnchorButton({ id }: { id: string }) {
  const [copied, copy] = useCopied();
  return (
    <button
      type="button" className={`icon-btn anchor-btn${copied ? " copied" : ""}`}
      aria-label={`Copiar enlace a la sección ${id}`}
      onClick={() => copy(`${window.location.origin}${window.location.pathname}#${id}`)}
    >
      {copied ? "✓" : "#"}
    </button>
  );
}

export function CodeBlock({ code }: { code: string }) {
  return (
    <div className="code-block">
      <CopyButton text={code} />
      <pre>{code}</pre>
    </div>
  );
}

export interface Column<T> {
  key: string; label: string;
  value: (row: T) => number | string | null | undefined;
  render?: (row: T) => ReactNode;
  sortable?: boolean;
}

/** Tabla financiera: orden por columna, buscador opcional, sparkbars vía render. */
export function DataTable<T>({
  columns, rows, rowKey, highlight, searchable, searchPlaceholder, maxHeight,
}: {
  columns: Column<T>[]; rows: T[];
  rowKey: (row: T) => string;
  highlight?: (row: T) => boolean;
  searchable?: (row: T) => string;
  searchPlaceholder?: string;
  maxHeight?: number;
}) {
  const [query, setQuery] = useState("");
  const [sort, setSort] = useState<{ key: string; dir: 1 | -1 } | null>(null);
  const visible = useMemo(() => {
    let out = rows;
    if (searchable && query.trim()) {
      const q = query.trim().toLowerCase();
      out = out.filter((r) => searchable(r).toLowerCase().includes(q));
    }
    if (sort) {
      const col = columns.find((c) => c.key === sort.key);
      if (col) {
        out = [...out].sort((a, b) => {
          const va = col.value(a); const vb = col.value(b);
          if (va == null && vb == null) return 0;
          if (va == null) return 1;
          if (vb == null) return -1;
          return (va < vb ? -1 : va > vb ? 1 : 0) * sort.dir;
        });
      }
    }
    return out;
  }, [rows, query, sort, columns, searchable]);
  return (
    <div>
      {searchable && (
        <div className="control-row">
          <input
            className="search-input" type="search" value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder={searchPlaceholder ?? "Buscar…"}
            aria-label={searchPlaceholder ?? "Buscar en la tabla"}
          />
          <span className="note">{visible.length} de {rows.length} filas</span>
        </div>
      )}
      <div className="table-wrap">
        <div className="table-scroll" style={maxHeight ? { maxHeight, overflowY: "auto" } : undefined}>
          <table>
            <thead>
              <tr>
                {columns.map((c) => (
                  <th
                    key={c.key}
                    className={c.sortable === false ? undefined : "sortable"}
                    aria-sort={sort?.key === c.key ? (sort.dir === 1 ? "ascending" : "descending") : undefined}
                    onClick={c.sortable === false ? undefined : () =>
                      setSort((s) => s?.key === c.key
                        ? { key: c.key, dir: s.dir === 1 ? -1 : 1 }
                        : { key: c.key, dir: -1 })}
                  >
                    {c.label}{sort?.key === c.key ? (sort.dir === 1 ? " ↑" : " ↓") : ""}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {visible.map((row) => (
                <tr key={rowKey(row)} className={highlight?.(row) ? "highlight" : undefined}>
                  {columns.map((c) => (
                    <td key={c.key}>{c.render ? c.render(row) : String(c.value(row) ?? "—")}</td>
                  ))}
                </tr>
              ))}
              {visible.length === 0 && (
                <tr><td colSpan={columns.length}>Sin filas para ese filtro.</td></tr>
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}

export function Sparkbar({ value, max, color }: { value: number; max: number; color: string }) {
  const w = max > 0 ? Math.max(0, Math.min(100, (value / max) * 100)) : 0;
  return (
    <span className="sparkbar" aria-hidden="true">
      <i style={{ width: `${w}%`, background: color }} />
    </span>
  );
}
