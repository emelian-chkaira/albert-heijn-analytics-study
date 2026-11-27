import { useState } from "react";

import { download } from "../../shared/api/client";
import { num } from "../../shared/lib/format";
import { DataTable } from "../../shared/ui/DataTable";
import { Card, Loaded, PageHeader, Select } from "../../shared/ui/ui";
import { type Dataset, useDatasets, useDeleteDataset, useProfile, useRows, useSql, useUpload } from "./api";

const EXAMPLES: [string, string][] = [
  ["Revenue and margin by category", "SELECT category, round(sum(revenue)) AS revenue, round(sum(margin)) AS margin\nFROM sales_lines\nGROUP BY category\nORDER BY revenue DESC"],
  ["Monthly baskets and basket value", "SELECT date_trunc('month', date) AS month, count(*) AS baskets, round(avg(revenue), 2) AS avg_basket\nFROM baskets\nGROUP BY month\nORDER BY month"],
  ["Weekend against weekdays", "SELECT weekday, count(*) AS baskets, round(avg(items), 2) AS items\nFROM baskets\nGROUP BY weekday\nORDER BY baskets DESC"],
  ["Top branches by margin (window function)", "SELECT branch, round(sum(margin)) AS margin,\n       rank() OVER (ORDER BY sum(margin) DESC) AS position\nFROM sales_lines\nGROUP BY branch\nORDER BY position"],
];

function Describe({ dataset }: { dataset: Dataset }) {
  const [profiling, setProfiling] = useState(false);
  const rows = useRows(dataset.key);
  const profile = useProfile(dataset.key, profiling);
  return (
    <Card title={dataset.title} hint={`${num(dataset.rows)} rows. One row is ${dataset.one_row_is}. ${dataset.note}`}>
      <p className="small">
        Columns: {dataset.columns.map((c) => `${c.name} (${c.kind})`).join(", ")}
      </p>
      <Loaded query={rows}>{(data) => <DataTable columns={data.columns} rows={data.rows} />}</Loaded>
      {!profiling && <button className="link" onClick={() => setProfiling(true)}>Profile every column</button>}
      {profiling && (
        <Loaded query={profile}>
          {(data) => (
            <DataTable
              columns={["name", "kind", "missing", "unique", "min", "max", "mean", "most_common"]}
              rows={data.columns.map((c) => ({
                name: c.name, kind: c.kind, missing: c.missing, unique: c.unique,
                min: c.min ?? null, max: c.max ?? null, mean: c.mean ?? null,
                most_common: c.top ? Object.keys(c.top).slice(0, 3).join(", ") : null,
              }))}
            />
          )}
        </Loaded>
      )}
    </Card>
  );
}

export default function ExplorePage() {
  const datasets = useDatasets();
  const upload = useUpload();
  const remove = useDeleteDataset();
  const run = useSql();
  const [key, setKey] = useState("sales_lines");
  const [sql, setSql] = useState(EXAMPLES[0][1]);
  const [error, setError] = useState("");
  const selected = datasets.data?.find((d) => d.key === key);

  return (
    <>
      <PageHeader title="Data and SQL">
        Query the analysis datasets with read-only SQL, or add your own CSV or Excel file, for example an export of your own receipts.
      </PageHeader>
      <div className="filters">
        <Select label="Dataset" value={key} onChange={(v) => { setKey(v); run.reset(); if (v.startsWith("upload_")) setSql("SELECT * FROM data LIMIT 50"); }}>
          {datasets.data?.map((d) => <option key={d.key} value={d.key}>{d.title}</option>)}
        </Select>
        <label className="field">
          <span>Add a file (.csv or .xlsx)</span>
          <input
            type="file"
            accept=".csv,.xlsx"
            onChange={(e) => {
              const file = e.target.files?.[0];
              if (file) upload.mutate(file, { onSuccess: (d) => { setKey(d.key); setSql("SELECT * FROM data LIMIT 50"); run.reset(); } });
              e.target.value = "";
            }}
          />
        </label>
        {selected?.uploaded && (
          <button onClick={() => { if (confirm(`Delete ${selected.title}?`)) remove.mutate(selected.key, { onSuccess: () => setKey("sales_lines") }); }}>
            Delete this file
          </button>
        )}
      </div>
      {upload.isPending && <p className="state">Reading and cleaning the file…</p>}
      {upload.error && <p className="state error">{upload.error.message}</p>}

      <Card title="SQL" hint="One SELECT at a time (DuckDB dialect). The chosen dataset is also available as the table 'data'.">
        <Select label="Examples" value="" onChange={(v) => { if (v !== "") { setKey("sales_lines"); setSql(EXAMPLES[Number(v)][1]); } }}>
          <option value="">Pick an example…</option>
          {EXAMPLES.map(([name], i) => <option key={name} value={i}>{name}</option>)}
        </Select>
        <textarea className="code" rows={6} spellCheck={false} value={sql} aria-label="SQL query" onChange={(e) => setSql(e.target.value)} />
        <div className="filters">
          <button onClick={() => run.mutate({ dataset: key, sql })} disabled={run.isPending || !sql.trim()}>
            {run.isPending ? "Running…" : "Run query"}
          </button>
          <button onClick={() => download("/api/data/export", "query.csv", { dataset: key, sql }).then(() => setError(""), (e: Error) => setError(e.message))}>
            Download CSV
          </button>
        </div>
        {(run.error || error) && <p className="state error">{run.error?.message ?? error}</p>}
        {run.data && <DataTable columns={run.data.columns} rows={run.data.rows} limit={200} />}
        {run.data?.truncated && <p className="hint">Only the first 500 rows are shown; the CSV holds up to 100,000.</p>}
      </Card>

      {selected && <Describe key={selected.key} dataset={selected} />}
    </>
  );
}
