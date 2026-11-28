// Every case is written in the same order, the order a decision maker reads in.

import type { ReactNode } from "react";
import { Link } from "react-router-dom";

import type { CaseInfo } from "./catalogue";

export interface Content {
  recommendation: string;
  confidence: "High" | "Medium" | "Low";
  why: string;                // why this much confidence
  kpis: ReactNode;
  evidence: ReactNode;
  limits: string[];
  change: string;             // what would change the recommendation
  next: string[];
}

export default function Layout({ info, content }: { info: CaseInfo; content: Content }) {
  const today = new Date().toLocaleDateString("en-GB", { day: "numeric", month: "long", year: "numeric" });
  return (
    <>
      <div className="row-between no-print">
        <Link to="/cases">← All case studies</Link>
        <button className="primary" onClick={() => window.print()}>Print or save as PDF</button>
      </div>
      <article className="report card case">
        <header>
          <p className="muted small">Case study · {today} · unofficial learning project, shopper data simulated</p>
          <h1>{info.question}</h1>
          <p className="muted">Asked by: {info.asker}</p>
        </header>
        <section className="answer-box">
          <h2>Recommendation</h2>
          <p className="verdict">{content.recommendation}</p>
          <p><b>Confidence: {content.confidence}.</b> {content.why}</p>
        </section>
        <section><h2>Key figures</h2>{content.kpis}</section>
        <section>
          <h2>Data and method</h2>
          <p><b>Data:</b> {info.data}</p>
          <ol>{info.method.map((m) => <li key={m}>{m}</li>)}</ol>
        </section>
        <section><h2>Evidence</h2>{content.evidence}</section>
        <section><h2>What this cannot tell you</h2><ul>{content.limits.map((l) => <li key={l}>{l}</li>)}</ul></section>
        <section><h2>What would change the answer</h2><p>{content.change}</p></section>
        <section>
          <h2>Next steps</h2>
          <ol>{content.next.map((n) => <li key={n}>{n}</li>)}</ol>
          <p className="no-print"><Link to={info.open.to}>{info.open.label} →</Link></p>
        </section>
      </article>
    </>
  );
}
