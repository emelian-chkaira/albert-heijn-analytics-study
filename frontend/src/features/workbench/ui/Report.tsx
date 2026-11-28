// The findings the reader kept, as one page that can be printed or saved as a PDF.

import type { Table } from "../domain/table.ts";
import { type ReportItem, Stats } from "./Result";

export default function Report({ table, question, items, remove }: {
  table: Table; question: string; items: ReportItem[]; remove: (id: string) => void;
}) {
  if (!items.length) {
    return <p className="state">Your report is empty. Run an analysis and press “Add to report”.</p>;
  }
  const today = new Date().toLocaleDateString("en-GB", { day: "numeric", month: "long", year: "numeric" });
  return (
    <>
      <div className="row-between no-print">
        <p className="hint">Print, or choose “Save as PDF” in the print window.</p>
        <button className="primary" onClick={() => window.print()}>Print or save as PDF</button>
      </div>
      <article className="report card">
        <header>
          <h1>Analysis report</h1>
          <p className="muted">{table.name} · {table.rows.toLocaleString("en-GB")} rows, {table.columns.length} columns · {today}</p>
        </header>
        {question && <section><h2>Question</h2><p>{question}</p></section>}
        <section>
          <h2>Short answer</h2>
          <ul>{items.map((i) => <li key={i.id}>{i.verdict}</li>)}</ul>
        </section>
        {items.map((i, n) => (
          <section key={i.id}>
            <div className="row-between">
              <h2>{n + 1}. {i.title}</h2>
              <button className="no-print" onClick={() => remove(i.id)}>Remove</button>
            </div>
            <p className="muted">{i.method}</p>
            <p><b>{i.verdict}</b></p>
            <ul>{i.meaning.map((m) => <li key={m}>{m}</li>)}</ul>
            <Stats stats={i.stats} />
            <p className="small"><b>Limits:</b> {i.cautions.join(" ")}</p>
          </section>
        ))}
      </article>
    </>
  );
}
