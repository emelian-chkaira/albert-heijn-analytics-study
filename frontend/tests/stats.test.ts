// The browser statistics must give the same answers as SciPy and statsmodels.
// Run: npm test

import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";

import * as s from "../src/shared/lib/stats/index.ts";

const ref = JSON.parse(readFileSync(new URL("./reference.json", import.meta.url), "utf8"));
const { a, b, c, x, y, z, ties_a, ties_b } = ref.data;

/** Equal to a relative tolerance, so that tiny p-values are really compared. */
function close(actual: number, expected: number, what: string, tolerance = 1e-7) {
  const scale = Math.max(Math.abs(expected), 1e-300);
  assert.ok(Math.abs(actual - expected) / scale < tolerance, `${what}: got ${actual}, expected ${expected}`);
}

test("descriptive statistics", () => {
  const got = s.summarise(c);
  for (const key of ["mean", "sd", "median", "q1", "q3", "skew"] as const) close(got[key], ref.describe[key], key);
});

test("intervals", () => {
  s.meanInterval(a).forEach((v, i) => close(v, ref.mean_interval[i], `mean interval ${i}`));
  s.shareInterval(7, 53).forEach((v, i) => close(v, ref.wilson[i], `wilson ${i}`));
});

test("Welch t-test", () => {
  const got = s.welch(a, b);
  close(got.t, ref.welch.t, "t");
  close(got.df, ref.welch.df, "df");
  close(got.p, ref.welch.p, "p");
  close(got.interval[0], ref.welch.low, "low");
  close(got.interval[1], ref.welch.high, "high");
});

test("ANOVA, chi-square and Mann-Whitney", () => {
  const f = s.anova([a, b, c]);
  close(f.f, ref.anova.f, "F");
  close(f.p, ref.anova.p, "F p");
  const chi = s.chiSquare(ref.table);
  close(chi.statistic, ref.chi.statistic, "chi");
  close(chi.p, ref.chi.p, "chi p");
  assert.equal(chi.df, ref.chi.df);
  const mw = s.mannWhitney(ties_a, ties_b);
  close(mw.u, ref.mann_whitney.u, "U");
  close(mw.p, ref.mann_whitney.p, "U p");
});

test("correlation", () => {
  const got = s.pearson(x, y);
  close(got.r, ref.pearson.r, "r");
  close(got.p, ref.pearson.p, "r p");
  close(got.interval[0], ref.pearson.low, "r low");
  close(got.interval[1], ref.pearson.high, "r high");
  close(s.spearman(x, y).r, ref.spearman.r, "rho");
  close(s.spearman(x, y).p, ref.spearman.p, "rho p");
});

test("linear regression", () => {
  const fit = s.linearRegression([x, z], y, ["x", "z"]);
  fit.coefficients.forEach((coefficient, i) => {
    close(coefficient.value, ref.ols.coef[i], `coefficient ${i}`);
    close(coefficient.error, ref.ols.se[i], `standard error ${i}`);
    close(coefficient.p, ref.ols.p[i], `p ${i}`);
    close(coefficient.interval[0], ref.ols.ci[i][0], `low ${i}`);
    close(coefficient.interval[1], ref.ols.ci[i][1], `high ${i}`);
  });
  close(fit.r2, ref.ols.r2, "r2");
  close(fit.adjustedR2, ref.ols.adj_r2, "adjusted r2");
  close(fit.modelP, ref.ols.model_p, "model p");
});

test("regression refuses an input that adds nothing", () => {
  assert.throws(() => s.linearRegression([x, x.map((v: number) => 2 * v + 1)], y, ["x", "double"]), /double/);
});

test("small tail probabilities and quantiles", () => {
  close(s.normalCdf(-5.5), ref.tails.normal, "normal");
  close(s.tTwoSided(9, 7), ref.tails.t, "t");
  close(s.fUpper(30, 4, 120), ref.tails.f, "f");
  close(s.chiSquareUpper(80, 6), ref.tails.chi, "chi");
  close(s.tQuantile(0.975, 3), ref.tails.t_quantile, "t quantile");
  close(s.normalQuantile(0.999), ref.tails.z_quantile, "z quantile");
});
