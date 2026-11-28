// Tests, intervals and regression. Each returns the numbers; wording them is the caller's job.

import { mean, sd, variance } from "./describe.ts";
import { chiSquareUpper, fUpper, normalCdf, normalQuantile, tQuantile, tTwoSided } from "./special.ts";

export type Interval = [number, number];

export function meanInterval(values: number[], level = 0.95): Interval {
  const half = tQuantile(0.5 + level / 2, values.length - 1) * (sd(values) / Math.sqrt(values.length));
  return [mean(values) - half, mean(values) + half];
}

/** Wilson interval for a share: well behaved near 0 and 1. */
export function shareInterval(hits: number, n: number, level = 0.95): Interval {
  const z = normalQuantile(0.5 + level / 2);
  const p = hits / n;
  const scale = 1 + (z * z) / n;
  const centre = (p + (z * z) / (2 * n)) / scale;
  const half = (z * Math.sqrt((p * (1 - p)) / n + (z * z) / (4 * n * n))) / scale;
  return [centre - half, centre + half];
}

/** Welch's t-test: two means, spreads allowed to differ. */
export function welch(a: number[], b: number[]) {
  const va = variance(a) / a.length;
  const vb = variance(b) / b.length;
  const difference = mean(a) - mean(b);
  const error = Math.sqrt(va + vb);
  const t = difference / error;
  const df = (va + vb) ** 2 / (va ** 2 / (a.length - 1) + vb ** 2 / (b.length - 1));
  const half = tQuantile(0.975, df) * error;
  const pooled = Math.sqrt(((a.length - 1) * variance(a) + (b.length - 1) * variance(b)) / (a.length + b.length - 2));
  return {
    difference, t, df, p: tTwoSided(t, df),
    interval: [difference - half, difference + half] as Interval,
    cohensD: difference / pooled,
  };
}

/** One-way analysis of variance. */
export function anova(groups: number[][]) {
  const all = groups.flat();
  const overall = mean(all);
  let between = 0;
  let within = 0;
  for (const g of groups) {
    const m = mean(g);
    between += g.length * (m - overall) ** 2;
    for (const v of g) within += (v - m) ** 2;
  }
  const dfBetween = groups.length - 1;
  const dfWithin = all.length - groups.length;
  const f = between / dfBetween / (within / dfWithin);
  return { f, dfBetween, dfWithin, p: fUpper(f, dfBetween, dfWithin), etaSquared: between / (between + within) };
}

/** Ranks with ties given their average rank. */
export function ranks(values: number[]): number[] {
  const order = values.map((v, i) => [v, i] as const).sort((a, b) => a[0] - b[0]);
  const result = new Array<number>(values.length);
  for (let i = 0; i < order.length;) {
    let j = i;
    while (j + 1 < order.length && order[j + 1][0] === order[i][0]) j++;
    for (let k = i; k <= j; k++) result[order[k][1]] = (i + j) / 2 + 1;
    i = j + 1;
  }
  return result;
}

/** Mann-Whitney U test (normal approximation with tie and continuity corrections). */
export function mannWhitney(a: number[], b: number[]) {
  const all = [...a, ...b];
  const r = ranks(all);
  const n1 = a.length;
  const n2 = b.length;
  const n = n1 + n2;
  const u = r.slice(0, n1).reduce((t, v) => t + v, 0) - (n1 * (n1 + 1)) / 2;
  const ties = new Map<number, number>();
  for (const v of all) ties.set(v, (ties.get(v) ?? 0) + 1);
  let tieSum = 0;
  for (const c of ties.values()) tieSum += c ** 3 - c;
  const spread = Math.sqrt(((n1 * n2) / 12) * (n + 1 - tieSum / (n * (n - 1))));
  const z = Math.max(Math.abs(u - (n1 * n2) / 2) - 0.5, 0) / spread;
  return { u, p: Math.min(2 * (1 - normalCdf(z)), 1) };
}

/** Chi-square test of independence on a table of counts (no continuity correction). */
export function chiSquare(table: number[][]) {
  const rowTotals = table.map((row) => row.reduce((t, v) => t + v, 0));
  const columnTotals = table[0].map((_, j) => table.reduce((t, row) => t + row[j], 0));
  const n = rowTotals.reduce((t, v) => t + v, 0);
  const expected = rowTotals.map((r) => columnTotals.map((c) => (r * c) / n));
  let statistic = 0;
  table.forEach((row, i) => row.forEach((v, j) => { statistic += (v - expected[i][j]) ** 2 / expected[i][j]; }));
  const df = (table.length - 1) * (table[0].length - 1);
  const smaller = Math.min(table.length, table[0].length) - 1;
  const flat = expected.flat();
  return {
    statistic, df, p: chiSquareUpper(statistic, df), expected,
    cramersV: Math.sqrt(statistic / (n * smaller)),
    smallCells: flat.filter((v) => v < 5).length / flat.length,
  };
}

/** Pearson correlation with its p-value and 95% interval. */
export function pearson(x: number[], y: number[]) {
  const mx = mean(x);
  const my = mean(y);
  let xy = 0;
  let xx = 0;
  let yy = 0;
  for (let i = 0; i < x.length; i++) {
    xy += (x[i] - mx) * (y[i] - my);
    xx += (x[i] - mx) ** 2;
    yy += (y[i] - my) ** 2;
  }
  const r = Math.max(-1, Math.min(1, xy / Math.sqrt(xx * yy)));
  const df = x.length - 2;
  const p = Math.abs(r) === 1 ? 0 : tTwoSided(r * Math.sqrt(df / (1 - r * r)), df);
  const z = Math.atanh(r);
  const half = 1.959963984540054 / Math.sqrt(x.length - 3);
  return { r, p, interval: [Math.tanh(z - half), Math.tanh(z + half)] as Interval };
}

export const spearman = (x: number[], y: number[]) => pearson(ranks(x), ranks(y));

export interface Coefficient { name: string; value: number; error: number; t: number; p: number; interval: Interval }

/**
 * Ordinary least squares with an intercept, solved through a QR decomposition.
 * `inputs[i]` holds the values of the i-th input. Throws when an input adds nothing new.
 */
export function linearRegression(inputs: number[][], y: number[], names: string[]) {
  const n = y.length;
  const columns = [new Array<number>(n).fill(1), ...inputs.map((c) => [...c])];
  const k = columns.length;
  if (n <= k) throw new Error("There are not enough complete rows for this many inputs.");

  const q: number[][] = [];
  const r = Array.from({ length: k }, () => new Array<number>(k).fill(0));
  const dot = (a: number[], b: number[]) => a.reduce((t, v, i) => t + v * b[i], 0);
  columns.forEach((column, j) => {
    const v = [...column];
    const length = Math.sqrt(dot(column, column));
    for (let pass = 0; pass < 2; pass++) {          // twice: keeps rounding errors out
      for (let i = 0; i < j; i++) {
        const along = dot(q[i], v);
        r[i][j] += along;
        for (let t = 0; t < n; t++) v[t] -= along * q[i][t];
      }
    }
    r[j][j] = Math.sqrt(dot(v, v));
    if (!(r[j][j] > 1e-9 * Math.max(length, 1))) {
      throw new Error(`"${names[j - 1]}" is constant or can be built from the other inputs. Remove it.`);
    }
    q.push(v.map((value) => value / r[j][j]));
  });

  // R is upper triangular: invert it, then beta = R^-1 Q'y and cov = s^2 R^-1 R^-T.
  const inverse = Array.from({ length: k }, () => new Array<number>(k).fill(0));
  for (let j = k - 1; j >= 0; j--) {
    inverse[j][j] = 1 / r[j][j];
    for (let i = j - 1; i >= 0; i--) {
      let total = 0;
      for (let m = i + 1; m <= j; m++) total += r[i][m] * inverse[m][j];
      inverse[i][j] = -total / r[i][i];
    }
  }
  const qty = q.map((column) => dot(column, y));
  const beta = inverse.map((row) => dot(row, qty));
  const fitted = y.map((_, i) => columns.reduce((t, c, j) => t + c[i] * beta[j], 0));
  const residuals = y.map((v, i) => v - fitted[i]);
  const unexplained = dot(residuals, residuals);
  const centre = mean(y);
  const total = y.reduce((t, v) => t + (v - centre) ** 2, 0);
  const df = n - k;
  const s2 = unexplained / df;
  const quantile = tQuantile(0.975, df);

  const coefficients: Coefficient[] = beta.map((value, j) => {
    const error = Math.sqrt(s2 * dot(inverse[j], inverse[j]));
    const t = value / error;
    return {
      name: j === 0 ? "Intercept" : names[j - 1], value, error, t, p: tTwoSided(t, df),
      interval: [value - quantile * error, value + quantile * error],
    };
  });
  const r2 = 1 - unexplained / total;
  const f = (total - unexplained) / (k - 1) / s2;
  return {
    coefficients, fitted, residuals, n, df, r2,
    adjustedR2: 1 - ((1 - r2) * (n - 1)) / df,
    rmse: Math.sqrt(unexplained / n),
    modelP: fUpper(f, k - 1, df),
  };
}
