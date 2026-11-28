// One result, always in the same order: answer, meaning, picture, numbers, cautions.

import type { ReactNode } from "react";

import { Term } from "../../../shared/ui/Term";
import type { Stat, Tone } from "../domain/findings.ts";

export interface ReportItem {
  id: string; title: string; method: string; verdict: string;
  meaning: string[]; stats: Stat[]; cautions: string[];
}

export function Stats({ stats }: { stats: Stat[] }) {
  return (
    <dl className="stats">
      {stats.map((s) => (
        <div key={s.label}>
          <dt>{s.term ? <Term id={s.term}>{s.label}</Term> : s.label}</dt>
          <dd>{s.value}</dd>
        </div>
      ))}
    </dl>
  );
}

export function Result({ item, tone, why, chart, children, added, onAdd }: {
  item: ReportItem; tone: Tone; why?: string; chart?: ReactNode; children?: ReactNode;
  added: boolean; onAdd: (item: ReportItem) => void;
}) {
  return (
    <section className="card result">
      <div className="row-between">
        <h2>{item.title}</h2>
        <button onClick={() => onAdd(item)} disabled={added}>{added ? "✓ In report" : "+ Add to report"}</button>
      </div>
      <p className={`verdict ${tone}`}>{item.verdict}</p>
      <p className="hint"><b>Method: {item.method}.</b> {why}</p>
      {item.meaning.length > 0 && <ul className="meaning">{item.meaning.map((m) => <li key={m}>{m}</li>)}</ul>}
      {chart}
      {children}
      <Stats stats={item.stats} />
      <div className="cautions">
        <h3>Before you act on this</h3>
        <ul>{item.cautions.map((c) => <li key={c}>{c}</li>)}</ul>
      </div>
    </section>
  );
}
