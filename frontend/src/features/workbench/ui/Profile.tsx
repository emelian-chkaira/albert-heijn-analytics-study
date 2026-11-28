// "Check the data": what each column holds and what is wrong with it.

import * as s from "../../../shared/lib/stats/index.ts";
import { Term } from "../../../shared/ui/Term";
import { fmt } from "../domain/findings.ts";
import type { Column, Table } from "../domain/table.ts";
import { Histogram } from "./Charts";

const day = (t: number) => new Date(t).toISOString().slice(0, 10);

function topValues(c: Column) {
  const counts = new Map<string, number>();
  c.text.forEach((v) => { if (v !== null) counts.set(v, (counts.get(v) ?? 0) + 1); });
  return [...counts].sort((a, b) => b[1] - a[1]);
}

function ColumnCard({ c, rows }: { c: Column; rows: number }) {
  const numbers = c.numbers.filter((v): v is number => v !== null);
  let body;
  if (c.type === "number" && numbers.length) {
    const d = s.summarise(numbers);
    const bins = s.histogram(numbers).map((b) => ({ label: `${fmt(b.from)} to ${fmt(b.to)}`, count: b.count }));
    body = (
      <>
        <Histogram data={bins} />
        <p className="hint range"><span>{fmt(d.min)}</span><span>{fmt(d.max)}</span></p>
        <dl className="stats compact">
          <div><dt><Term id="mean">Mean</Term></dt><dd>{fmt(d.mean)}</dd></div>
          <div><dt><Term id="median">Median</Term></dt><dd>{fmt(d.median)}</dd></div>
          <div><dt><Term id="sd">Std. dev.</Term></dt><dd>{fmt(d.sd)}</dd></div>
        </dl>
        {d.outliers > 0 && <p className="small warn">{d.outliers} <Term id="outlier">outliers</Term> beyond 1.5 <Term id="quartile">IQR</Term>.</p>}
        {Math.abs(d.skew) > 1 && <p className="small warn">Strongly <Term id="skew">skewed</Term>: prefer the median to the mean.</p>}
      </>
    );
  } else if (c.type === "date") {
    const times = c.numbers.filter((v): v is number => v !== null);
    body = (
      <p>From <b>{day(times.reduce((a, b) => Math.min(a, b), Infinity))}</b> to <b>{day(times.reduce((a, b) => Math.max(a, b), -Infinity))}</b>.</p>
    );
  } else {
    const values = topValues(c).slice(0, 6);
    const top = values[0]?.[1] ?? 1;
    body = c.type === "category" ? (
      <ul className="bars">
        {values.map(([name, count]) => (
          <li key={name}><span title={name}>{name}</span><div><i style={{ width: `${(count / top) * 100}%` }} /></div><b>{count}</b></li>
        ))}
      </ul>
    ) : <p className="hint">{c.distinct} different values, for example “{values[0]?.[0] ?? "none"}”. Looks like an ID or free text, so it is not tested.</p>;
  }
  return (
    <section className="card">
      <div className="row-between">
        <h2 className="column-name">{c.name}</h2>
        <span className="badge info">{c.type}</span>
      </div>
      {c.missing > 0 && <p className="small warn">{c.missing} missing ({((c.missing / rows) * 100).toFixed(1)}%).</p>}
      {c.distinct === 1 && <p className="small warn">Only one value: it cannot explain anything.</p>}
      {body}
    </section>
  );
}

export default function Profile({ table }: { table: Table }) {
  const missing = table.columns.reduce((t, c) => t + c.missing, 0);
  return (
    <>
      <p className="hint">
        <b>Read this before testing anything.</b> {table.rows.toLocaleString("en-GB")} rows, {table.columns.length} columns,{" "}
        {missing} missing cells, {table.duplicates} repeated rows. If a column has the wrong type, fix it in the file
        and load it again. Day-first dates (31-12-2026) are assumed.
        {table.truncated && " Only the first 50,000 rows were read."}
      </p>
      <div className="profile-grid">{table.columns.map((c) => <ColumnCard key={c.name} c={c} rows={table.rows} />)}</div>
    </>
  );
}
