import { type FormEvent, useState } from "react";

import { Card, PageHeader } from "../../shared/ui/ui";
import { useDocSearch } from "./api";

const EXAMPLES = [
  "Why does the flyer avoid products that were recently on promotion?",
  "How is the forecast error measured?",
  "Why does Docker still show old code?",
  "Are the differences between branches measured from real sales?",
];

export default function AssistantPage() {
  const [draft, setDraft] = useState("");
  const [asked, setAsked] = useState("");
  const result = useDocSearch(asked);

  const submit = (event: FormEvent) => {
    event.preventDefault();
    setAsked(draft.trim());
  };

  return (
    <>
      <PageHeader title="Assistant">
        Ask a question about how this project works. Step one of the assistant is search by meaning:
        a Hugging Face embedding model finds the passages of the README and build journal closest to your
        question. The answer-writing model comes next; for now you see the evidence it would be given.
      </PageHeader>
      <Card title="Ask">
        <form className="ask" onSubmit={submit}>
          <input
            value={draft}
            onChange={(e) => setDraft(e.target.value)}
            placeholder="e.g. Why does the flyer avoid recently promoted products?"
            aria-label="Question"
          />
          <button type="submit" disabled={draft.trim().length < 2}>Search</button>
        </form>
        <p className="muted small">
          Try:{" "}
          {EXAMPLES.map((example) => (
            <button key={example} className="link" onClick={() => { setDraft(example); setAsked(example); }}>
              {example}
            </button>
          ))}
        </p>
      </Card>
      {asked && (
        <Card title="Closest passages" hint="Higher score = closer in meaning (1 is identical)">
          {result.isLoading && <p>Searching…</p>}
          {result.error && <p className="bad">{(result.error as Error).message}</p>}
          {result.data?.hits.map((hit, i) => (
            <article key={i} className="passage">
              <header>
                <strong>{hit.heading}</strong>
                <span className="muted small">{hit.source} · score {hit.score.toFixed(3)}</span>
              </header>
              <p>{hit.text}</p>
            </article>
          ))}
        </Card>
      )}
    </>
  );
}
