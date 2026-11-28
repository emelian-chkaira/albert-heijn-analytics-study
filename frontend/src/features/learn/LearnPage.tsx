// The map of this learning project: a business question, the statistics, and where to try it.

import { useState } from "react";
import { Link } from "react-router-dom";

import { PageHeader } from "../../shared/ui/ui";
import { useFacts } from "./api";
import { CASES, TOPICS } from "./cases";
import "./learn.css";

export default function LearnPage() {
  const facts = useFacts();
  const [topic, setTopic] = useState<(typeof TOPICS)[number]>("All");
  const shown = CASES.filter((c) => topic === "All" || c.topic === topic);

  return (
    <>
      <PageHeader title="Pick a method">
        A learning project to learn statistics, forecasting and analytics through real retail use cases. Pick a
        question, see which method answers it and what can fool you, then try it.
      </PageHeader>
      <div className="chips topic-chips" role="group" aria-label="Topic">
        {TOPICS.map((t) => (
          <button key={t} className={t === topic ? "on" : ""} aria-pressed={t === topic} onClick={() => setTopic(t)}>
            {t} ({t === "All" ? CASES.length : CASES.filter((c) => c.topic === t).length})
          </button>
        ))}
      </div>
      <div className="case-grid">
        {shown.map((c) => (
          <article key={c.question} className="card case">
            <span className="case-topic">{c.topic} · asked by: {c.who}</span>
            <h2>{c.question}</h2>
            <p className="case-method">{c.method}</p>
            <p>{c.how}</p>
            <p className="case-trap"><strong>What can fool you:</strong> {c.trap}</p>
            {c.fact && <p className="case-fact">{facts[c.fact] ?? "Loading the result…"}</p>}
            <Link to={c.to}>Try it: {c.open} →</Link>
          </article>
        ))}
      </div>
      <p className="muted small">
        The numbers come from this project's own models on simulated shoppers. They show how the methods behave,
        not how any real company performs.
      </p>
    </>
  );
}
