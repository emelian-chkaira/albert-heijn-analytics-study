// The CSV workbench: reading files, choosing the right test, and finding effects that were
// deliberately built into the practice data.

import assert from "node:assert/strict";
import { test } from "node:test";

import { compare, scan } from "../src/features/workbench/domain/findings.ts";
import { overTime, predict } from "../src/features/workbench/domain/models.ts";
import { sampleCsv } from "../src/features/workbench/domain/sample.ts";
import { detectDelimiter, parseDate, parseDelimited, parseNumber, readTable } from "../src/features/workbench/domain/table.ts";

const sample = readTable("sample.csv", sampleCsv());
const type = (name: string) => sample.columns.find((c) => c.name === name)!.type;

test("reads quotes, semicolons and European numbers", () => {
  assert.equal(detectDelimiter('a;b\n"x;y";2'), ";");
  assert.deepEqual(parseDelimited('a,b\r\n"he said ""hi""","1,5"\n'), [["a", "b"], ['he said "hi"', "1,5"]]);
  assert.equal(parseNumber("1.234,56", true), 1234.56);
  assert.equal(parseNumber("€ 1,234.56", false), 1234.56);
  assert.equal(parseNumber("12 apples", false), null);
  const table = readTable("eu.csv", "price;code\n1,50;007\n2,25;010\n3,00;011");
  assert.deepEqual(table.columns[0].numbers, [1.5, 2.25, 3]);
  assert.notEqual(table.columns[1].type, "number");   // a leading zero marks a label
});

test("reads dates and rejects impossible ones", () => {
  assert.equal(parseDate("2026-03-01"), Date.UTC(2026, 2, 1));
  assert.equal(parseDate("01-03-2026"), Date.UTC(2026, 2, 1));
  assert.equal(parseDate("2026-02-30"), null);
});

test("types the columns of the practice file", () => {
  assert.equal(sample.rows, 546);
  assert.equal(type("date"), "date");
  assert.equal(type("shop"), "category");
  assert.equal(type("units"), "number");
});

test("picks the test that fits the column types", () => {
  assert.equal(compare(sample, "temperature", "units").method, "Correlation and simple regression");
  assert.equal(compare(sample, "promotion", "units").method, "Welch t-test");
  assert.equal(compare(sample, "units", "shop").method, "One-way ANOVA");
  assert.equal(compare(sample, "shop", "promotion").method, "Chi-square test of association");
  assert.throws(() => compare(sample, "date", "units"), /Over time/);
  assert.throws(() => compare(sample, "units", "units"), /different/);
});

test("finds the built-in effects and not the invented one", () => {
  const promotion = compare(sample, "promotion", "units");
  assert.ok(promotion.p < 0.001);
  assert.match(promotion.verdict, /higher for yes than for no/);
  assert.ok(compare(sample, "loyalty_app_campaign", "units").p > 0.05);
  const found = scan(sample);
  assert.ok(found.findings.length > 0);
  assert.ok(found.findings.every((f) => !f.id.includes("loyalty")));
});

test("sees the growth and the weekly pattern", () => {
  const result = overTime(sample, "date", "units", "sum", "day");
  assert.ok(result.weekdays);
  assert.equal([...result.weekdays].sort((a, b) => b.value - a.value)[0].day, "Sat");
  assert.equal(overTime(sample, "date", "units", "sum").period, "week");
});

test("regression recovers the direction of each effect", () => {
  const model = predict(sample, "units", ["promotion", "temperature", "shop"]);
  const value = (name: string) => model.rows.find((r) => r.name === name)!.value;
  assert.ok(value("promotion: yes") > 15);
  assert.ok(value("temperature") > 0);
  assert.throws(() => predict(sample, "units", ["date"]), /different values/);
});

test("does not run statistics on a column that follows from another", () => {
  const price = compare(sample, "promotion", "price");
  assert.equal(price.method, "No test needed");
  const doubled = readTable("d.csv", "a,b\n" + [1, 2, 3, 5, 8, 13, 21].map((v) => `${v},${v * 2 + 1}`).join("\n"));
  assert.ok(compare(doubled, "a", "b").fixed);
  assert.ok(scan(sample).findings.every((f) => !f.fixed));
});
