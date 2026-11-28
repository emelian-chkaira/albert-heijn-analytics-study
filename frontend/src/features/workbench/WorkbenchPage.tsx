// Bring your own CSV: check it, test it, model it and write it up. The file is read by the
// browser and never sent anywhere.

import { type DragEvent, useState } from "react";

import { PageHeader } from "../../shared/ui/ui";
import { SAMPLE_TRUTH, sampleCsv } from "./domain/sample.ts";
import { readTable, type Table } from "./domain/table.ts";
import { Compare, Predict, StartHere, Trend } from "./ui/Analyses";
import Profile from "./ui/Profile";
import Report from "./ui/Report";
import type { ReportItem } from "./ui/Result";
import "./workbench.css";

const MAX_BYTES = 15 * 1024 * 1024;

const TABS = [
  { id: "check", label: "1. Check the data" },
  { id: "start", label: "2. Start here" },
  { id: "compare", label: "3. Compare two columns" },
  { id: "time", label: "4. Over time" },
  { id: "predict", label: "5. Predict a number" },
  { id: "report", label: "6. Report" },
] as const;
type Tab = (typeof TABS)[number]["id"];

export default function WorkbenchPage() {
  const [table, setTable] = useState<Table | null>(null);
  const [isSample, setSample] = useState(false);
  const [tab, setTab] = useState<Tab>("check");
  const [question, setQuestion] = useState("");
  const [items, setItems] = useState<ReportItem[]>([]);
  const [error, setError] = useState("");
  const [over, setOver] = useState(false);

  const open = (name: string, text: string, sample = false) => {
    try {
      setTable(readTable(name, text));
      setSample(sample);
      setItems([]);
      setTab("check");
      setError("");
    } catch (problem) {
      setError(problem instanceof Error ? problem.message : String(problem));
    }
  };
  const load = async (file: File | undefined) => {
    if (!file) return;
    if (/\.xlsx?$/i.test(file.name)) return setError("Excel files are not read here. Save the sheet as CSV first.");
    if (file.size > MAX_BYTES) return setError("The file is larger than 15 MB. Take a smaller extract.");
    open(file.name, await file.text());
  };
  const drop = (event: DragEvent) => {
    event.preventDefault();
    setOver(false);
    void load(event.dataTransfer.files[0]);
  };

  const report = {
    inReport: (id: string) => items.some((i) => i.id === id),
    add: (item: ReportItem) => setItems((all) => (all.some((i) => i.id === item.id) ? all : [...all, item])),
  };
  const key = table ? `${table.name}:${table.rows}:${table.columns.length}` : "";

  return (
    <div className="workbench">
      <div className="no-print">
        <PageHeader title="Analyse your own CSV">
          Load a table and get each result in plain words: what was tested, what it means, and what could be wrong.
          Your file stays in this browser tab; it is not uploaded.
        </PageHeader>
      </div>

      <section
        className={over ? "dropzone over no-print" : "dropzone no-print"}
        onDragOver={(e) => { e.preventDefault(); setOver(true); }} onDragLeave={() => setOver(false)} onDrop={drop}
      >
        <div>
          <strong>{table ? `Loaded: ${table.name}` : "Drop a CSV file here"}</strong>
          <p className="hint">One header line, one row per record. Commas, semicolons or tabs. For example sales per day, survey answers or your own expenses.</p>
        </div>
        <label className="button primary">
          Choose a file
          <input type="file" accept=".csv,.tsv,.txt,text/csv" onChange={(e) => { void load(e.target.files?.[0]); e.target.value = ""; }} />
        </label>
        <button onClick={() => open("practice-sales.csv", sampleCsv(), true)}>Use practice data</button>
      </section>
      {error && <p className="state error no-print" role="alert">{error}</p>}

      {!table && (
        <div className="grid-3 no-print">
          <section className="card"><h2>What you get</h2><p>A data quality check, an automatic scan for real relationships, the right test for any two columns, trends and a regression.</p></section>
          <section className="card"><h2>How it is checked</h2><p>The statistics are written for this project and compared with SciPy and statsmodels in its automated tests.</p></section>
          <section className="card"><h2>What it is not</h2><p>It finds associations in the rows you give it. It cannot know how they were collected, or prove cause.</p></section>
        </div>
      )}

      {table && (
        <>
          {isSample && (
            <details className="sample-note no-print">
              <summary>This is invented practice data. See what was planted in it, to check the results.</summary>
              <ul>{SAMPLE_TRUTH.map((line) => <li key={line}>{line}</li>)}</ul>
            </details>
          )}
          <label className="field grow no-print">
            <span>What are you trying to find out? (goes into your report)</span>
            <input type="text" value={question} onChange={(e) => setQuestion(e.target.value)} placeholder="Do promotions raise the number of units we sell?" />
          </label>
          <div className="tabs no-print" role="tablist" aria-label="Analysis steps">
            {TABS.map((t) => (
              <button key={t.id} role="tab" aria-selected={tab === t.id} className={tab === t.id ? "on" : ""} onClick={() => setTab(t.id)}>
                {t.label}{t.id === "report" && items.length > 0 && <b>{items.length}</b>}
              </button>
            ))}
          </div>
          <div className="tab-body" key={key}>
            {tab === "check" && <Profile table={table} />}
            {tab === "start" && <StartHere table={table} report={report} />}
            {tab === "compare" && <Compare table={table} report={report} />}
            {tab === "time" && <Trend table={table} report={report} />}
            {tab === "predict" && <Predict table={table} report={report} />}
            {tab === "report" && <Report table={table} question={question} items={items} remove={(id) => setItems(items.filter((i) => i.id !== id))} />}
          </div>
        </>
      )}
    </div>
  );
}
