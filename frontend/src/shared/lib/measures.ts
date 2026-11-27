// How to print a business measure, given its unit.
import { eur, eurCents } from "./format";

const count = new Intl.NumberFormat("en-GB", { maximumFractionDigits: 0 });

export type Unit = "eur" | "pct" | "count";

export function formatMeasure(value: number | null | undefined, unit: Unit): string {
  if (value === null || value === undefined) return "–";
  if (unit === "pct") return `${value.toFixed(1)}%`;
  if (unit === "eur") return Math.abs(value) < 1000 ? eurCents(value) : eur(value);
  return count.format(value);
}

export const change = (v: number | null | undefined) =>
  v === null || v === undefined ? "–" : `${v >= 0 ? "+" : ""}${v.toFixed(1)}%`;

const compact = new Intl.NumberFormat("en-GB", { notation: "compact", maximumFractionDigits: 1 });
export const short = (v: number) => (Math.abs(v) >= 1000 ? compact.format(v) : String(Math.round(v * 100) / 100));
