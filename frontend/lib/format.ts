// Formato es-MX, seguro ante null/undefined/NaN.
const nf = (digits: number) =>
  new Intl.NumberFormat("es-MX", {
    minimumFractionDigits: digits,
    maximumFractionDigits: digits,
  });

export const NA = "—";

export function pct(v: number | null | undefined, digits = 1): string {
  if (v == null || !Number.isFinite(v)) return NA;
  return `${nf(digits).format(v * 100)}%`;
}

export function num(v: number | null | undefined, digits = 2): string {
  if (v == null || !Number.isFinite(v)) return NA;
  return nf(digits).format(v);
}

export function int(v: number | null | undefined): string {
  if (v == null || !Number.isFinite(v)) return NA;
  return new Intl.NumberFormat("es-MX", { maximumFractionDigits: 0 }).format(v);
}

export function usd(v: number | null | undefined, digits = 0): string {
  if (v == null || !Number.isFinite(v)) return NA;
  return `$${nf(digits).format(v)} USD`;
}

export function score(v: number | null | undefined): string {
  if (v == null || !Number.isFinite(v)) return NA;
  return nf(1).format(v);
}

/** Fecha ISO (YYYY-MM-DD) → texto largo es-419, sin depender de zona horaria. */
export function fechaLarga(iso: string | null | undefined): string {
  if (!iso) return NA;
  const [y, m, d] = iso.slice(0, 10).split("-").map(Number);
  if (!y || !m || !d) return iso;
  const meses = [
    "enero", "febrero", "marzo", "abril", "mayo", "junio",
    "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre",
  ];
  return `${d} de ${meses[m - 1]} de ${y}`;
}
