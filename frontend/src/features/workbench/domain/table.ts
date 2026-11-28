// Reading a text file into typed columns. Pure functions: nothing here touches the page.

export const MAX_ROWS = 50_000;

export type ColumnType = "number" | "date" | "category" | "text";

export interface Column {
  name: string;
  type: ColumnType;
  text: (string | null)[];
  numbers: (number | null)[];   // numbers, or the time stamp of a date
  missing: number;
  distinct: number;
}

export interface Table {
  name: string;
  columns: Column[];
  rows: number;
  duplicates: number;
  truncated: boolean;
}

/** The separator that splits the first lines most consistently. */
export function detectDelimiter(text: string): string {
  const lines = text.split(/\r?\n/).filter(Boolean).slice(0, 10);
  const count = (line: string, mark: string) => {
    let quoted = false;
    let found = 0;
    for (const ch of line) {
      if (ch === '"') quoted = !quoted;
      else if (!quoted && ch === mark) found++;
    }
    return found;
  };
  const scored = [",", ";", "\t", "|"].map((mark) => {
    const counts = lines.map((line) => count(line, mark));
    const same = counts.filter((c) => c === counts[0]).length;
    return { mark, score: counts[0] > 0 ? same * 1000 + counts[0] : 0 };
  });
  return scored.sort((a, b) => b.score - a.score)[0].mark;
}

/** Splits delimited text into rows of cells, honouring quotes. */
export function parseDelimited(text: string, delimiter = detectDelimiter(text), limit = MAX_ROWS + 2): string[][] {
  const rows: string[][] = [];
  let row: string[] = [];
  let cell = "";
  let quoted = false;
  const endRow = () => {
    row.push(cell);
    if (row.some((c) => c.trim() !== "")) rows.push(row);
    row = [];
    cell = "";
  };
  const body = text.replace(/^﻿/, "");
  for (let i = 0; i < body.length && rows.length < limit; i++) {
    const ch = body[i];
    if (quoted) {
      if (ch !== '"') cell += ch;
      else if (body[i + 1] === '"') { cell += '"'; i++; }
      else quoted = false;
    } else if (ch === '"' && cell === "") quoted = true;
    else if (ch === delimiter) { row.push(cell); cell = ""; }
    else if (ch === "\n") endRow();
    else if (ch !== "\r") cell += ch;
  }
  if ((cell !== "" || row.length) && rows.length < limit) endRow();
  return rows;
}

const MISSING = new Set(["", "na", "n/a", "nan", "null", "none", "-", "?"]);

/** "1.234,56" when commas mark decimals, otherwise "1,234.56". */
export function parseNumber(raw: string, commaDecimals: boolean): number | null {
  let s = raw.trim().replace(/^[€$£]\s*|\s*[€$£%]$/g, "").replace(/\s/g, "");
  const grouped = commaDecimals ? /^[+-]?\d{1,3}(\.\d{3})+(,\d+)?$/ : /^[+-]?\d{1,3}(,\d{3})+(\.\d+)?$/;
  if (grouped.test(s)) s = s.replaceAll(commaDecimals ? "." : ",", "");
  if (commaDecimals) s = s.replace(",", ".");
  if (!/^[+-]?(\d+(\.\d*)?|\.\d+)([eE][+-]?\d+)?$/.test(s)) return null;
  const value = Number(s);
  return Number.isFinite(value) ? value : null;
}

/** Year first (2026-03-01) or day first (01-03-2026), which is the Dutch habit. */
export function parseDate(raw: string): number | null {
  const s = raw.trim();
  let m = /^(\d{4})[-/](\d{1,2})[-/](\d{1,2})([ T]\d{1,2}:\d{2}(:\d{2}(\.\d+)?)?(Z|[+-]\d{2}:?\d{2})?)?$/.exec(s);
  let parts = m ? [+m[1], +m[2], +m[3]] : null;
  if (!parts) {
    m = /^(\d{1,2})[-/.](\d{1,2})[-/.](\d{4})$/.exec(s);
    parts = m ? [+m[3], +m[2], +m[1]] : null;
  }
  if (!parts) return null;
  const [year, month, day] = parts;
  const time = Date.UTC(year, month - 1, day);
  return new Date(time).getUTCMonth() === month - 1 && day >= 1 ? time : null;
}

function makeColumn(name: string, cells: string[]): Column {
  const text = cells.map((c) => (MISSING.has(c.trim().toLowerCase()) ? null : c.trim()));
  const present = text.filter((v): v is string => v !== null);
  const distinct = new Set(present).size;
  const commaDecimals = present.some((v) => /\d,\d{1,2}$|\d,\d{4,}$/.test(v) && !v.includes(", "))
    && !present.some((v) => /\d\.\d{1,2}$/.test(v));
  const share = (parsed: (number | null)[]) => parsed.filter((v) => v !== null).length / Math.max(present.length, 1);
  const numbers = text.map((v) => (v === null ? null : parseNumber(v, commaDecimals)));
  // Codes with a leading zero ("0042") are labels, not amounts.
  const code = present.some((v) => /^0\d+$/.test(v));
  let type: ColumnType = distinct <= 50 && distinct < Math.max(present.length * 0.6, 3) ? "category" : "text";
  let values: (number | null)[] = text.map(() => null);
  if (present.length && !code && share(numbers) >= 0.95) {
    type = "number";
    values = numbers;
  } else {
    const dates = text.map((v) => (v === null ? null : parseDate(v)));
    if (present.length && share(dates) >= 0.95) {
      type = "date";
      values = dates;
    }
  }
  return { name, type, text, numbers: values, missing: text.length - present.length, distinct };
}

export function readTable(name: string, source: string): Table {
  const rows = parseDelimited(source);
  if (rows.length < 2) throw new Error("The file needs a header line and at least one row of data.");
  const header = rows[0].map((h, i) => h.trim() || `column ${i + 1}`);
  if (header.length < 1 || header.length > 200) throw new Error("The file needs between 1 and 200 columns.");
  const seen = new Map<string, number>();
  const names = header.map((h) => {
    const n = (seen.get(h) ?? 0) + 1;
    seen.set(h, n);
    return n > 1 ? `${h} (${n})` : h;
  });
  const body = rows.slice(1, MAX_ROWS + 1);
  const columns = names.map((n, i) => makeColumn(n, body.map((r) => r[i] ?? "")));
  const duplicates = body.length - new Set(body.map((r) => JSON.stringify(r))).size;
  return { name, columns, rows: body.length, duplicates, truncated: rows.length - 1 > MAX_ROWS };
}

export const column = (table: Table, name: string) => {
  const found = table.columns.find((c) => c.name === name);
  if (!found) throw new Error(`There is no column "${name}".`);
  return found;
};

/** The column a reader most likely cares about: an amount, judging by its name. */
export function likelyOutcome(columns: Column[]): string {
  const named = columns.find((c) => /revenue|sales|units|amount|total|profit|spend|qty|quantity|count|orders/i.test(c.name));
  return (named ?? columns[columns.length - 1])?.name ?? "";
}

/** Adding up temperatures or prices means nothing: those are averaged. */
export const averaged = (name: string) => /temp|price|rate|score|age|percent|share|rating|avg|average|mean/i.test(name);

/** Columns that can split rows into groups: categories, and numbers with few values. */
export const groupable = (c: Column) =>
  c.distinct >= 2 && (c.type === "category" || (c.type === "number" && c.distinct <= 8));
