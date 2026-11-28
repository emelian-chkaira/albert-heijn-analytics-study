// The three ways of questioning a table: two columns, time, and a model.

import { useMemo, useState } from "react";
import { CartesianGrid, Bar, BarChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";

import { short } from "../../../shared/lib/measures";
import { Select } from "../../../shared/ui/ui";
import { compare, type Finding, fmt, fmtP, scan } from "../domain/findings.ts";
import { overTime, predict } from "../domain/models.ts";
import { averaged, groupable, likelyOutcome, type Table } from "../domain/table.ts";
import { FindingChart, ScatterPlot, SeriesChart } from "./Charts";
import { type ReportItem, Result } from "./Result";

export interface Reporting { inReport: (id: string) => boolean; add: (item: ReportItem) => void }

/** Runs a calculation and turns its refusal into a readable message. */
function attempt<T>(run: () => T): { value?: T; error?: string } {
  try {
    return { value: run() };
  } catch (error) {
    return { error: error instanceof Error ? error.message : String(error) };
  }
}

const item = (f: Finding): ReportItem => ({
  id: f.id, title: f.title, method: f.method, verdict: f.verdict, meaning: f.meaning, stats: f.stats, cautions: f.cautions,
});

function FindingResult({ finding, report }: { finding: Finding; report: Reporting }) {
  return (
    <Result item={item(finding)} tone={finding.tone} why={finding.why} added={report.inReport(finding.id)} onAdd={report.add}
      chart={finding.chart && <FindingChart chart={finding.chart} />} />
  );
}

export function StartHere({ table, report }: { table: Table; report: Reporting }) {
  const found = useMemo(() => scan(table), [table]);
  return (
    <>
      <p className="hint">
        <b>Every sensible pair of columns was tested: {found.tests} tests.</b> With that many, some would look
        significant by luck, so only results with p below {fmtP(found.bar) === "< 0.001" ? found.bar.toExponential(1) : found.bar.toFixed(4)} (0.05 divided
        by the number of tests) are shown, strongest first. {found.survivors} passed
        {found.survivors > found.findings.length ? `; the ${found.findings.length} strongest are below.` : "."} Obvious
        links, such as units and revenue, are expected: look for the ones you did not know.
      </p>
      {found.findings.length === 0 && <p className="state">Nothing passed the stricter bar. That is a result too: this data shows no clear relationships.</p>}
      {found.findings.map((f) => <FindingResult key={f.id} finding={f} report={report} />)}
    </>
  );
}

export function Compare({ table, report }: { table: Table; report: Reporting }) {
  const usable = table.columns.filter((c) => c.type === "number" || groupable(c));
  const outcome = likelyOutcome(usable.filter((c) => c.type === "number")) || (usable[1]?.name ?? "");
  const [first, setFirst] = useState(usable.find((c) => c.name !== outcome)?.name ?? "");
  const [second, setSecond] = useState(outcome);
  const result = useMemo(() => attempt(() => compare(table, first, second)), [table, first, second]);
  if (usable.length < 2) return <p className="state">This needs two columns that hold numbers or categories.</p>;
  return (
    <>
      <p className="hint">Pick any two columns. The test is chosen from their types, and you are told why.</p>
      <div className="filters">
        <Select label="First column (what might explain)" value={first} onChange={setFirst}>
          {usable.map((c) => <option key={c.name} value={c.name}>{c.name} ({c.type})</option>)}
        </Select>
        <Select label="Second column (what you care about)" value={second} onChange={setSecond}>
          {usable.map((c) => <option key={c.name} value={c.name}>{c.name} ({c.type})</option>)}
        </Select>
      </div>
      {result.error && <p className="state error">{result.error}</p>}
      {result.value && <FindingResult key={result.value.id} finding={result.value} report={report} />}
    </>
  );
}

export function Trend({ table, report }: { table: Table; report: Reporting }) {
  const dates = table.columns.filter((c) => c.type === "date");
  const numbers = table.columns.filter((c) => c.type === "number");
  const [date, setDate] = useState(dates[0]?.name ?? "");
  const [value, setValue] = useState(likelyOutcome(numbers));
  const [chosenHow, setHow] = useState<"sum" | "mean" | null>(null);
  const how = chosenHow ?? (averaged(value) ? "mean" : "sum");
  const [period, setPeriod] = useState<"" | "day" | "week" | "month">("");
  const result = useMemo(() => attempt(() => overTime(table, date, value, how, period || undefined)), [table, date, value, how, period]);
  if (!dates.length || !numbers.length) return <p className="state">This needs a date column and a number column.</p>;
  const r = result.value;
  return (
    <>
      <div className="filters">
        <Select label="Date" value={date} onChange={setDate}>{dates.map((c) => <option key={c.name}>{c.name}</option>)}</Select>
        <Select label="Value" value={value} onChange={setValue}>{numbers.map((c) => <option key={c.name}>{c.name}</option>)}</Select>
        <Select label="Combine rows by" value={how} onChange={(v) => setHow(v as "sum" | "mean")}>
          <option value="sum">Adding them up</option>
          <option value="mean">Averaging them</option>
        </Select>
        <Select label="Period" value={period} onChange={(v) => setPeriod(v as typeof period)}>
          <option value="">Automatic</option><option value="day">Day</option><option value="week">Week</option><option value="month">Month</option>
        </Select>
      </div>
      {result.error && <p className="state error">{result.error}</p>}
      {r && (
        <Result
          item={{ id: `time:${date}:${value}:${how}:${r.period}`, title: r.title, method: "Moving average and linear trend", verdict: r.verdict, meaning: r.meaning, stats: r.stats, cautions: r.cautions }}
          tone={r.tone} why="Time order matters, so the values are plotted in order, smoothed and fitted with a straight line."
          added={report.inReport(`time:${date}:${value}:${how}:${r.period}`)} onAdd={report.add}
          chart={<SeriesChart series={r.series} />}
        >
          {r.weekdays && (
            <>
              <h3>Average by weekday</h3>
              <ResponsiveContainer width="100%" height={180}>
                <BarChart data={r.weekdays} margin={{ top: 4, right: 8, bottom: 0, left: 8 }}>
                  <CartesianGrid vertical={false} />
                  <XAxis dataKey="day" />
                  <YAxis tickFormatter={short} width={56} />
                  <Tooltip formatter={(v: number) => [fmt(v, 4), "Average"]} cursor={{ fill: "var(--surface-2)" }} />
                  <Bar isAnimationActive={false} dataKey="value" fill="var(--seg-1)" radius={[4, 4, 0, 0]} maxBarSize={36} />
                </BarChart>
              </ResponsiveContainer>
            </>
          )}
        </Result>
      )}
    </>
  );
}

export function Predict({ table, report }: { table: Table; report: Reporting }) {
  const numbers = table.columns.filter((c) => c.type === "number");
  const candidates = table.columns.filter((c) => c.type === "number" || (groupable(c) && c.distinct <= 12));
  const [target, setTarget] = useState(likelyOutcome(numbers));
  const [chosen, setChosen] = useState<string[]>([]);
  const inputs = chosen.filter((n) => n !== target);
  const result = useMemo(
    () => (inputs.length ? attempt(() => predict(table, target, inputs)) : {}),
    [table, target, inputs.join("")],   // eslint-disable-line react-hooks/exhaustive-deps
  );
  if (!numbers.length || candidates.length < 2) return <p className="state">This needs a number to predict and at least one other column.</p>;
  const r = result.value;
  const id = `model:${target}:${inputs.join("+")}`;
  return (
    <>
      <p className="hint">
        <b>Linear regression.</b> Choose the number to explain, then tick what might drive it. Leave out columns
        calculated from the target (revenue when predicting units): they make the model look perfect and mean nothing.
      </p>
      <div className="filters">
        <Select label="Number to predict" value={target} onChange={setTarget}>{numbers.map((c) => <option key={c.name}>{c.name}</option>)}</Select>
        <fieldset className="checks">
          <legend>Inputs</legend>
          {candidates.filter((c) => c.name !== target).map((c) => (
            <label key={c.name} className="check">
              <input type="checkbox" checked={chosen.includes(c.name)}
                onChange={(e) => setChosen(e.target.checked ? [...chosen, c.name] : chosen.filter((n) => n !== c.name))} />
              {c.name}
            </label>
          ))}
        </fieldset>
      </div>
      {!inputs.length && <p className="state">Tick at least one input.</p>}
      {result.error && <p className="state error">{result.error}</p>}
      {r && (
        <Result
          item={{
            id, title: r.title, method: "Multiple linear regression", verdict: r.verdict, stats: r.stats, cautions: r.cautions,
            meaning: r.rows.map((row) => `${row.plain} ${row.p < 0.05 ? "" : "(Could be chance.)"}`.trim()),
          }}
          tone={r.tone} why="It estimates the effect of each input while holding the others fixed."
          added={report.inReport(id)} onAdd={report.add}
        >
          <div className="table-wrap">
            <table>
              <thead><tr><th>Input</th><th className="right">Coefficient</th><th className="right">95% range</th><th className="right">p-value</th></tr></thead>
              <tbody>
                {r.rows.map((row) => (
                  <tr key={row.name}>
                    <td>{row.name}</td><td className="right">{fmt(row.value)}</td>
                    <td className="right">{fmt(row.low)} to {fmt(row.high)}</td><td className="right">{fmtP(row.p)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <div className="grid-2">
            <div><h3>Predicted against actual</h3><ScatterPlot x="predicted" y="actual" points={r.predicted} /><p className="hint">A good model puts dots near a straight diagonal.</p></div>
            <div><h3>Errors</h3><ScatterPlot x="predicted" y="error" points={r.residuals} zero /><p className="hint">A good model leaves a shapeless cloud around zero.</p></div>
          </div>
        </Result>
      )}
    </>
  );
}
