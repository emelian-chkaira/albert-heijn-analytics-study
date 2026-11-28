// Choosing the right analysis for the columns picked, running it and saying what it means.

import * as s from "../../../shared/lib/stats/index.ts";
import { column, groupable, type Column, type Table } from "./table.ts";

export type Tone = "good" | "warn" | "info";

export interface Stat { label: string; value: string; term?: string }

export type Chart =
  | { kind: "scatter"; x: string; y: string; points: { x: number; y: number }[]; line?: [number, number][] }
  | { kind: "groups"; y: string; groups: { group: string; mean: number; low: number; high: number; n: number }[] }
  | { kind: "shares"; categories: string[]; rows: { group: string; n: number; shares: number[] }[] };

export interface Finding {
  id: string;
  title: string;
  method: string;
  why: string;          // why this method fits these columns
  verdict: string;      // one sentence answer
  tone: Tone;
  meaning: string[];    // what it means, in plain words
  cautions: string[];
  stats: Stat[];
  chart?: Chart;
  strength: number;     // 0..1, used to rank automatic findings
  p: number;
  fixed?: boolean;      // one column is calculated from the other: nothing to test
}

export const fmt = (v: number, digits = 3): string => {
  if (!Number.isFinite(v)) return "–";
  if (v !== 0 && Math.abs(v) < 0.001) return v.toExponential(1);
  return v.toLocaleString("en-GB", Math.abs(v) >= 1000 ? { maximumFractionDigits: 0 } : { maximumSignificantDigits: digits });
};
export const fmtP = (p: number) => (p < 0.001 ? "< 0.001" : p.toFixed(3));
const percent = (v: number) => `${(v * 100).toFixed(0)}%`;
const range = ([low, high]: [number, number]) => `${fmt(low)} to ${fmt(high)}`;

const word = (value: number, [small, medium, large]: [number, number, number]) =>
  value >= large ? "strong" : value >= medium ? "moderate" : value >= small ? "weak" : "negligible";

const chanceLine = (p: number) =>
  p < 0.05
    ? `If there were no real relationship, a result like this would appear ${p < 0.001 ? "less than 1 time in 1,000" : `about ${percent(p)} of the time`}. It is hard to put down to chance.`
    : `Even with no real relationship, a result like this would appear about ${percent(p)} of the time. It could easily be chance.`;

const CAUSE = "This is an association. Only a controlled experiment can show that one causes the other.";
const smallSample = (n: number) => (n < 30 ? [`Only ${n} complete rows: treat the result as a hint.`] : []);

/** One column follows exactly from the other, so statistics about chance would be nonsense. */
function determined(from: string, to: string, rows: number, chart: Chart): Finding {
  return {
    id: `pair:${from}:${to}`,
    title: `${from} and ${to}`,
    method: "No test needed",
    why: `Every value of ${to} follows exactly from ${from}, so there is no variation left for chance to explain.`,
    verdict: `${to} is completely determined by ${from}.`,
    tone: "info",
    meaning: ["This is usually a rule or a formula (a price list, a total, a unit conversion), not a discovery."],
    cautions: ["Do not use one of these columns to predict the other in a model."],
    stats: [{ label: "Rows used", value: fmt(rows, 6), term: "samplesize" }],
    chart, strength: 0, p: 1, fixed: true,
  };
}

// ---- number against number ----------------------------------------------------------------
function numberNumber(a: Column, b: Column): Finding {
  const x: number[] = [];
  const y: number[] = [];
  a.numbers.forEach((v, i) => {
    const w = b.numbers[i];
    if (v !== null && w !== null) { x.push(v); y.push(w); }
  });
  if (x.length < 5 || new Set(x).size < 2 || new Set(y).size < 2) {
    throw new Error("These two columns need at least 5 complete rows and some variation.");
  }
  const r = s.pearson(x, y);
  const rho = s.spearman(x, y);
  const fit = s.linearRegression([x], y, [a.name]);
  const slope = fit.coefficients[1];
  const strength = word(Math.abs(r.r), [0.1, 0.3, 0.5]);
  const direction = r.r >= 0 ? "higher" : "lower";
  const significant = r.p < 0.05;
  const low = Math.min(...x);
  const high = Math.max(...x);
  const every = Math.max(1, Math.ceil(x.length / 600));
  const curved = Math.abs(rho.r) - Math.abs(r.r) > 0.1;
  const chart: Chart = {
    kind: "scatter", x: a.name, y: b.name,
    points: x.filter((_, i) => i % every === 0).map((v, i) => ({ x: v, y: y[i * every] })),
    line: [[low, fit.coefficients[0].value + slope.value * low], [high, fit.coefficients[0].value + slope.value * high]],
  };
  if (1 - fit.r2 < 1e-10) return determined(a.name, b.name, x.length, chart);
  return {
    id: `pair:${a.name}:${b.name}`,
    title: `${a.name} and ${b.name}`,
    method: "Correlation and simple regression",
    why: "Both columns are numbers, so the question is whether they move together.",
    verdict: significant && strength !== "negligible"
      ? `Rows with higher ${a.name} tend to have ${direction} ${b.name} (${strength} relationship).`
      : `No clear straight-line relationship between ${a.name} and ${b.name}.`,
    tone: significant && strength !== "negligible" ? "good" : "warn",
    meaning: [
      `When ${a.name} is 1 higher, ${b.name} is ${fmt(Math.abs(slope.value))} ${slope.value >= 0 ? "higher" : "lower"} on average (95% range of the slope: ${range(slope.interval)}).`,
      `${a.name} accounts for ${percent(fit.r2)} of the variation in ${b.name}.`,
      chanceLine(r.p),
    ],
    cautions: [
      CAUSE,
      ...(curved ? ["The rank correlation is much stronger than r: the link may be curved, or outliers are hiding it."] : []),
      ...(Math.abs(r.r) - Math.abs(rho.r) > 0.15 ? ["r is much stronger than the rank correlation: a few extreme points may be creating it. Look at the chart."] : []),
      ...smallSample(x.length),
    ],
    stats: [
      { label: "Correlation r", value: fmt(r.r), term: "correlation" },
      { label: "95% interval of r", value: range(r.interval), term: "ci" },
      { label: "p-value", value: fmtP(r.p), term: "pvalue" },
      { label: "Rank correlation", value: fmt(rho.r), term: "spearman" },
      { label: "R²", value: fmt(fit.r2), term: "r2" },
      { label: "Rows used", value: fmt(x.length, 6), term: "samplesize" },
    ],
    chart,
    strength: Math.abs(r.r), p: r.p,
  };
}

// ---- number across groups -----------------------------------------------------------------
const MAX_GROUPS = 8;

function split(group: Column, value: Column) {
  const found = new Map<string, number[]>();
  group.text.forEach((g, i) => {
    const v = value.numbers[i];
    if (g === null || v === null) return;
    const list = found.get(g);
    if (list) list.push(v);
    else found.set(g, [v]);
  });
  return [...found].filter(([, v]) => v.length >= 2).sort((a, b) => b[1].length - a[1].length);
}

function groupNumber(group: Column, value: Column): Finding {
  const all = split(group, value);
  const kept = all.slice(0, MAX_GROUPS);
  if (kept.length < 2) throw new Error("There need to be two groups with at least 2 values each.");
  const values = kept.map(([, v]) => v);
  if (new Set(values.flat()).size < 2) throw new Error(`${value.name} does not vary.`);
  const groups = kept.map(([name, v]) => {
    const [low, high] = s.meanInterval(v);
    return { group: name, mean: s.mean(v), low, high, n: v.length };
  });
  const sorted = [...groups].sort((a, b) => b.mean - a.mean);
  const top = sorted[0];
  const bottom = sorted[sorted.length - 1];
  const cautions = [CAUSE];
  if (all.length > MAX_GROUPS) cautions.push(`Only the ${MAX_GROUPS} largest groups are compared.`);
  if (kept.some(([, v]) => v.length < 20)) cautions.push("Some groups are small, so their averages are uncertain.");
  if (values.flat().length > 2 && Math.abs(s.skewness(values.flat())) > 1.5) cautions.push(`${value.name} is strongly skewed, so averages are pulled by large values.`);
  const base = {
    id: `pair:${group.name}:${value.name}`,
    title: `${value.name} by ${group.name}`,
    chart: { kind: "groups" as const, y: value.name, groups },
  };
  const overall = s.mean(values.flat());
  const unexplained = values.reduce((t, list) => { const m = s.mean(list); return t + list.reduce((u, v) => u + (v - m) ** 2, 0); }, 0);
  const total = values.flat().reduce((t, v) => t + (v - overall) ** 2, 0);
  if (unexplained <= total * 1e-10) return { ...determined(group.name, value.name, values.flat().length, base.chart), id: base.id, title: base.title };

  if (values.length === 2) {
    const [a, b] = values;
    const t = s.welch(a, b);
    const check = s.mannWhitney(a, b);
    const size = word(Math.abs(t.cohensD), [0.2, 0.5, 0.8]);
    if ((t.p < 0.05) !== (check.p < 0.05)) cautions.push("The rank-based check disagrees with the t-test: outliers or skew matter here.");
    const significant = t.p < 0.05;
    const higher = t.difference >= 0 ? groups[0] : groups[1];
    const lower = t.difference >= 0 ? groups[1] : groups[0];
    return {
      ...base,
      method: "Welch t-test",
      why: `${value.name} is a number and ${group.name} splits the rows into two groups, so the question is whether the two averages differ.`,
      verdict: significant
        ? `Average ${value.name} is higher for ${higher.group} than for ${lower.group}.`
        : `No clear difference in ${value.name} between ${groups[0].group} and ${groups[1].group}.`,
      tone: significant ? "good" : "warn",
      meaning: [
        `Average: ${fmt(higher.mean)} against ${fmt(lower.mean)}, a difference of ${fmt(Math.abs(t.difference))}.`,
        t.interval[0] * t.interval[1] > 0
          ? `The true gap is plausibly between ${fmt(Math.min(...t.interval.map(Math.abs)))} and ${fmt(Math.max(...t.interval.map(Math.abs)))}.`
          : `The true difference (${groups[0].group} minus ${groups[1].group}) is plausibly between ${fmt(t.interval[0])} and ${fmt(t.interval[1])}, so it may be zero.`,
        `The size of the gap is ${size} compared with how much values vary.`,
        chanceLine(t.p),
      ],
      cautions: [...cautions, ...smallSample(a.length + b.length)],
      stats: [
        { label: "Difference", value: fmt(t.difference), term: "effect" },
        { label: "95% interval", value: range(t.interval), term: "ci" },
        { label: "p-value", value: fmtP(t.p), term: "pvalue" },
        { label: "Cohen's d", value: fmt(t.cohensD), term: "cohen" },
        { label: "t statistic", value: fmt(t.t), term: "ttest" },
        { label: "Rank test p", value: fmtP(check.p) },
      ],
      strength: Math.min(Math.abs(t.cohensD) / 1.6, 1), p: t.p,
    };
  }

  const f = s.anova(values);
  const significant = f.p < 0.05;
  const size = word(f.etaSquared, [0.01, 0.06, 0.14]);
  return {
    ...base,
    method: "One-way ANOVA",
    why: `${value.name} is a number and ${group.name} has ${values.length} groups. One test for all groups avoids testing every pair.`,
    verdict: significant
      ? `Average ${value.name} differs between the groups of ${group.name}: highest for ${top.group}, lowest for ${bottom.group}.`
      : `No clear difference in ${value.name} between the groups of ${group.name}.`,
    tone: significant ? "good" : "warn",
    meaning: [
      `${top.group} averages ${fmt(top.mean)}, ${bottom.group} averages ${fmt(bottom.mean)}.`,
      `${group.name} accounts for ${percent(f.etaSquared)} of the variation in ${value.name} (${size}).`,
      chanceLine(f.p),
    ],
    cautions: [...cautions, "The test says that some groups differ, not which pairs."],
    stats: [
      { label: "F statistic", value: fmt(f.f), term: "anova" },
      { label: "p-value", value: fmtP(f.p), term: "pvalue" },
      { label: "Explained (eta²)", value: fmt(f.etaSquared), term: "effect" },
      { label: "Groups", value: fmt(values.length) },
      { label: "Rows used", value: fmt(values.flat().length, 6), term: "samplesize" },
    ],
    strength: Math.min(Math.sqrt(f.etaSquared) * 1.2, 1), p: f.p,
  };
}

// ---- group against group ------------------------------------------------------------------
function groupGroup(a: Column, b: Column): Finding {
  const top = (c: Column) => {
    const counts = new Map<string, number>();
    c.text.forEach((v) => { if (v !== null) counts.set(v, (counts.get(v) ?? 0) + 1); });
    return [...counts].sort((x, y) => y[1] - x[1]).slice(0, MAX_GROUPS).map(([v]) => v);
  };
  const rows = top(a);
  const categories = top(b);
  const table = rows.map(() => categories.map(() => 0));
  a.text.forEach((v, i) => {
    const r = rows.indexOf(v ?? "");
    const k = categories.indexOf(b.text[i] ?? "");
    if (r >= 0 && k >= 0) table[r][k]++;
  });
  const used = table.flat().reduce((t, v) => t + v, 0);
  if (rows.length < 2 || categories.length < 2 || table.some((r) => !r.some(Boolean))
    || categories.some((_, k) => !table.some((r) => r[k]))) {
    throw new Error("Both columns need at least two groups that occur together.");
  }
  const test = s.chiSquare(table);
  const strength = word(test.cramersV, [0.1, 0.3, 0.5]);
  const significant = test.p < 0.05;
  // The cell that is furthest from what independence would give.
  let best = { r: 0, k: 0, gap: 0 };
  table.forEach((row, r) => row.forEach((v, k) => {
    const gap = (v - test.expected[r][k]) / Math.sqrt(test.expected[r][k]);
    if (gap > best.gap) best = { r, k, gap };
  }));
  const rowTotal = (r: number) => table[r].reduce((t, v) => t + v, 0);
  const columnShare = table.reduce((t, row) => t + row[best.k], 0) / used;
  return {
    id: `pair:${a.name}:${b.name}`,
    title: `${a.name} and ${b.name}`,
    method: "Chi-square test of association",
    why: "Both columns are categories, so the question is whether the mix of one changes with the other.",
    verdict: significant
      ? `${a.name} and ${b.name} are related (${strength} link).`
      : `No clear link between ${a.name} and ${b.name}.`,
    tone: significant ? "good" : "warn",
    meaning: [
      `Biggest surprise: among "${rows[best.r]}", ${percent(table[best.r][best.k] / rowTotal(best.r))} are "${categories[best.k]}", against ${percent(columnShare)} overall.`,
      chanceLine(test.p),
    ],
    cautions: [
      CAUSE,
      ...(test.smallCells > 0.2 ? ["Many cells expect fewer than 5 rows, so the p-value is not reliable. Merge small categories."] : []),
      ...(a.distinct > MAX_GROUPS || b.distinct > MAX_GROUPS ? [`Only the ${MAX_GROUPS} most common values are used.`] : []),
    ],
    stats: [
      { label: "Chi-square", value: fmt(test.statistic), term: "chisquare" },
      { label: "Degrees of freedom", value: fmt(test.df) },
      { label: "p-value", value: fmtP(test.p), term: "pvalue" },
      { label: "Cramér's V", value: fmt(test.cramersV), term: "cramer" },
      { label: "Rows used", value: fmt(used, 6), term: "samplesize" },
    ],
    chart: { kind: "shares", categories, rows: rows.map((group, r) => ({ group, n: rowTotal(r), shares: table[r].map((v) => v / rowTotal(r)) })) },
    strength: test.cramersV, p: test.p,
  };
}

/** Picks the analysis from the types of the two columns. */
export function compare(table: Table, first: string, second: string): Finding {
  if (first === second) throw new Error("Pick two different columns.");
  const a = column(table, first);
  const b = column(table, second);
  if (a.type === "number" && b.type === "number") {
    // A number with very few values (0/1, a rating) is better read as groups.
    if (a.distinct === 2) return groupNumber(a, b);
    if (b.distinct === 2) return groupNumber(b, a);
    return numberNumber(a, b);
  }
  if (b.type === "number" && groupable(a)) return groupNumber(a, b);
  if (a.type === "number" && groupable(b)) return groupNumber(b, a);
  if (groupable(a) && groupable(b)) return groupGroup(a, b);
  if (a.type === "date" || b.type === "date") throw new Error("For dates, use the 'Over time' tab.");
  throw new Error("One of these columns has too many different values to group (an ID or free text).");
}

/** Every sensible pair, strongest first, with the number of tests that were run. */
export function scan(table: Table, limit = 6) {
  const usable = table.columns.filter((c) => c.type === "number" || groupable(c)).slice(0, 15);
  const found: Finding[] = [];
  let tests = 0;
  for (let i = 0; i < usable.length; i++) {
    for (let j = i + 1; j < usable.length; j++) {
      try {
        const result = compare(table, usable[i].name, usable[j].name);
        if (result.fixed) continue;
        found.push(result);
        tests++;
      } catch {
        // Not every pair can be tested.
      }
    }
  }
  // Bonferroni: with many tests, each has to clear a stricter bar.
  const bar = 0.05 / Math.max(tests, 1);
  const survivors = found.filter((f) => f.p < bar).sort((a, b) => b.strength - a.strength);
  return { tests, bar, findings: survivors.slice(0, limit), survivors: survivors.length };
}
