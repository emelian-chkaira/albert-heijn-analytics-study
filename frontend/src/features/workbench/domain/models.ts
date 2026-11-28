// Two analyses with more than two columns: change over time, and predicting a number.

import * as s from "../../../shared/lib/stats/index.ts";
import { fmt, fmtP, type Stat, type Tone } from "./findings.ts";
import { column, type Table } from "./table.ts";

const DAY = 86_400_000;
const iso = (time: number) => new Date(time).toISOString().slice(0, 10);

export type Period = "day" | "week" | "month";

const startOf = (time: number, period: Period) => {
  const d = new Date(time);
  if (period === "month") return Date.UTC(d.getUTCFullYear(), d.getUTCMonth(), 1);
  const midnight = Date.UTC(d.getUTCFullYear(), d.getUTCMonth(), d.getUTCDate());
  return period === "week" ? midnight - ((d.getUTCDay() + 6) % 7) * DAY : midnight;
};

export interface TimeResult {
  title: string; verdict: string; tone: Tone; meaning: string[]; cautions: string[]; stats: Stat[];
  series: { date: string; value: number; smooth: number | null; trend: number }[];
  weekdays: { day: string; value: number }[] | null;
  period: Period; window: number;
}

export function overTime(table: Table, dateName: string, valueName: string, how: "sum" | "mean", period?: Period): TimeResult {
  const dates = column(table, dateName);
  const values = column(table, valueName);
  const pairs: [number, number][] = [];
  dates.numbers.forEach((d, i) => {
    const v = values.numbers[i];
    if (d !== null && v !== null) pairs.push([d, v]);
  });
  if (pairs.length < 3) throw new Error("There are not enough rows with both a date and a value.");
  const span = (pairs.reduce((m, p) => Math.max(m, p[0]), -Infinity) - pairs.reduce((m, p) => Math.min(m, p[0]), Infinity)) / DAY;
  const chosen: Period = period ?? (span <= 120 ? "day" : span <= 800 ? "week" : "month");
  const buckets = new Map<number, number[]>();
  for (const [d, v] of pairs) {
    const key = startOf(d, chosen);
    const list = buckets.get(key);
    if (list) list.push(v);
    else buckets.set(key, [v]);
  }
  const points = [...buckets].sort((a, b) => a[0] - b[0])
    .map(([time, list]) => ({ time, value: how === "sum" ? s.sum(list) : s.mean(list) }));
  if (points.length < 6) throw new Error(`Only ${points.length} ${chosen}s of data: at least 6 are needed to talk about a trend.`);

  const steps = points.map((p) => (p.time - points[0].time) / (chosen === "month" ? 30.4375 * DAY : chosen === "week" ? 7 * DAY : DAY));
  const y = points.map((p) => p.value);
  const fit = s.linearRegression([steps], y, ["time"]);
  const [intercept, slope] = fit.coefficients;
  const window = chosen === "day" ? 7 : chosen === "week" ? 4 : 3;
  const series = points.map((p, i) => ({
    date: iso(p.time),
    value: p.value,
    smooth: i >= window - 1 ? s.mean(y.slice(i - window + 1, i + 1)) : null,
    trend: intercept.value + slope.value * steps[i],
  }));

  let weekdays: TimeResult["weekdays"] = null;
  if (chosen === "day" && points.length >= 21) {
    const names = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"];
    const byDay = names.map(() => [] as number[]);
    points.forEach((p) => byDay[(new Date(p.time).getUTCDay() + 6) % 7].push(p.value));
    if (byDay.filter((d) => d.length).length >= 5) {
      weekdays = names.map((day, i) => ({ day, value: byDay[i].length ? s.mean(byDay[i]) : 0 })).filter((_, i) => byDay[i].length);
    }
  }

  const level = s.mean(y);
  const share = level === 0 ? 0 : slope.value / Math.abs(level);
  const significant = slope.p < 0.05;
  return {
    title: `${valueName} over time`,
    verdict: significant
      ? `${valueName} is ${slope.value > 0 ? "rising" : "falling"} by about ${fmt(Math.abs(slope.value))} per ${chosen}.`
      : `No clear upward or downward trend in ${valueName}.`,
    tone: significant ? "good" : "warn",
    meaning: [
      `The ${how === "sum" ? "total" : "average"} per ${chosen} is typically ${fmt(level)}; the straight-line change is ${share >= 0 ? "+" : ""}${(share * 100).toFixed(1)}% of that per ${chosen}.`,
      `The thin line is each ${chosen}; the thick line averages ${window} ${chosen}s to remove noise.`,
      ...(weekdays ? [`Weekly pattern: highest on ${[...weekdays].sort((a, b) => b.value - a.value)[0].day}, lowest on ${[...weekdays].sort((a, b) => a.value - b.value)[0].day}.`] : []),
    ],
    cautions: [
      "Neighbouring periods are related, so the p-value of a trend is optimistic.",
      "A straight line cannot show seasons. Do not extend it far into the future.",
      ...(how === "sum" ? [`The first and last ${chosen} may be incomplete, which lowers their total.`] : []),
    ],
    stats: [
      { label: `Change per ${chosen}`, value: fmt(slope.value), term: "regression" },
      { label: "95% interval", value: `${fmt(slope.interval[0])} to ${fmt(slope.interval[1])}`, term: "ci" },
      { label: "p-value", value: fmtP(slope.p), term: "pvalue" },
      { label: "R² of the line", value: fmt(fit.r2), term: "r2" },
      { label: `${chosen}s`, value: fmt(points.length, 6) },
    ],
    series, weekdays, period: chosen, window,
  };
}

export interface ModelRow { name: string; value: number; low: number; high: number; p: number; plain: string }
export interface ModelResult {
  title: string; verdict: string; tone: Tone; cautions: string[]; stats: Stat[]; rows: ModelRow[];
  predicted: { x: number; y: number }[];
  residuals: { x: number; y: number }[];
}

export function predict(table: Table, targetName: string, inputNames: string[]): ModelResult {
  const target = column(table, targetName);
  if (target.type !== "number") throw new Error("The column to predict must be a number.");
  if (!inputNames.length) throw new Error("Pick at least one input.");
  const inputs = inputNames.map((n) => column(table, n));
  const keep: number[] = [];
  for (let i = 0; i < table.rows; i++) {
    if (target.numbers[i] !== null && inputs.every((c) => (c.type === "number" ? c.numbers[i] : c.text[i]) !== null)) keep.push(i);
  }

  const design: number[][] = [];
  const names: string[] = [];
  const explain: ((value: number) => string)[] = [];
  const more = (v: number) => `${fmt(Math.abs(v))} ${v >= 0 ? "higher" : "lower"}`;
  for (const c of inputs) {
    if (c.type === "number") {
      design.push(keep.map((i) => c.numbers[i] as number));
      names.push(c.name);
      explain.push((v) => `Each extra unit of ${c.name}: ${targetName} ${more(v)}, other inputs unchanged.`);
      continue;
    }
    const counts = new Map<string, number>();
    keep.forEach((i) => counts.set(c.text[i] as string, (counts.get(c.text[i] as string) ?? 0) + 1));
    const levels = [...counts].sort((a, b) => b[1] - a[1]).map(([v]) => v);
    if (levels.length < 2) throw new Error(`"${c.name}" has only one value.`);
    if (levels.length > 12) throw new Error(`"${c.name}" has ${levels.length} different values. Pick a column with at most 12.`);
    const base = levels[0];
    for (const level of levels.slice(1)) {
      design.push(keep.map((i) => (c.text[i] === level ? 1 : 0)));
      names.push(`${c.name}: ${level}`);
      explain.push((v) => `${c.name} = ${level} instead of ${base}: ${targetName} ${more(v)}.`);
    }
  }
  const y = keep.map((i) => target.numbers[i] as number);
  const fit = s.linearRegression(design, y, names);
  const rows = fit.coefficients.slice(1).map((c, i) => ({
    name: c.name, value: c.value, low: c.interval[0], high: c.interval[1], p: c.p, plain: explain[i](c.value),
  }));
  const every = Math.max(1, Math.ceil(y.length / 600));
  const pick = <T,>(list: T[]) => list.filter((_, i) => i % every === 0);
  const quality = fit.r2 >= 0.7 ? "explains most" : fit.r2 >= 0.4 ? "explains a good part" : fit.r2 >= 0.15 ? "explains some" : "explains little";
  const cautions = [
    "A coefficient shows what goes together with the outcome, not what would happen if you changed it.",
    "R² here is measured on the same rows the model learned from, so new data will usually do worse.",
  ];
  if (y.length < 10 * names.length) cautions.push("Fewer than 10 rows per input: the model is likely to be fitting noise.");
  if (Math.abs(s.skewness(fit.residuals)) > 1) cautions.push("The errors are lopsided. A transformed target (for example a logarithm) may fit better.");
  const spread = (list: number[]) => s.sd(list);
  const half = Math.floor(fit.fitted.length / 2);
  const order = fit.fitted.map((v, i) => [v, fit.residuals[i]]).sort((a, b) => a[0] - b[0]);
  const lowSpread = spread(order.slice(0, half).map((o) => o[1]));
  const highSpread = spread(order.slice(half).map((o) => o[1]));
  if (y.length > 20 && Math.max(lowSpread, highSpread) > 2 * Math.min(lowSpread, highSpread)) {
    cautions.push("The errors grow with the prediction, so the intervals are only approximate.");
  }
  return {
    title: `What goes with ${targetName}`,
    verdict: `The model ${quality} of the differences in ${targetName} (R² ${fmt(fit.r2, 2)}); a typical miss is ${fmt(fit.rmse)}.`,
    tone: fit.r2 >= 0.15 && fit.modelP < 0.05 ? "good" : "warn",
    cautions,
    stats: [
      { label: "R²", value: fmt(fit.r2), term: "r2" },
      { label: "Adjusted R²", value: fmt(fit.adjustedR2), term: "r2" },
      { label: "Typical miss (RMSE)", value: fmt(fit.rmse), term: "residual" },
      { label: "Model p-value", value: fmtP(fit.modelP), term: "pvalue" },
      { label: "Rows used", value: fmt(fit.n, 6), term: "samplesize" },
    ],
    rows,
    predicted: pick(fit.fitted.map((v, i) => ({ x: v, y: y[i] }))),
    residuals: pick(fit.fitted.map((v, i) => ({ x: v, y: fit.residuals[i] }))),
  };
}
