import { type FormEvent, useState } from "react";

import { Artifacts } from "../../shared/ui/Artifacts";
import { Badge, Card, PageHeader } from "../../shared/ui/ui";
import { AnswerText } from "./AnswerText";
import { type Answer, useAsk, useStatus } from "./api";

const EXAMPLES = [
  "How was our quarterly performance?",
  "Forecast revenue for the next weeks",
  "Why did revenue change?",
  "How price sensitive are the categories?",
  "Which products are bought together?",
  "Can we predict which customers will churn?",
  "Revenue by branch",
];

interface Exchange extends Answer { question: string }

export default function AnalystPage() {
  const status = useStatus();
  const ask = useAsk();
  const [question, setQuestion] = useState("");
  const [log, setLog] = useState<Exchange[]>([]);

  const send = (text: string) => {
    const asked = text.trim();
    if (asked.length < 2 || ask.isPending) return;
    const history = log.slice(-6).map((e) => ({ question: e.question, answer: e.answer.slice(0, 8000) }));
    ask.mutate({ question: asked, history }, {
      onSuccess: (answer) => { setLog((l) => [...l, { ...answer, question: asked }]); setQuestion(""); },
    });
  };
  const submit = (event: FormEvent) => { event.preventDefault(); send(question); };

  return (
    <>
      <PageHeader title="AI analyst">
        Ask about sales, customers, pricing or the future. The analyst picks the tools, runs them on the data and shows what it used.
      </PageHeader>
      {status.data && (
        <p>
          <Badge tone={status.data.mode === "claude" ? "good" : "warn"}>
            {status.data.mode === "claude" ? "Claude" : "Offline rules"}
          </Badge>{" "}
          <span className="hint">
            {status.data.mode === "claude"
              ? "Questions and the figures the tools return are sent to Anthropic's API."
              : "No API key is set, so a rule-based planner handles common question types only. Set ANTHROPIC_API_KEY to use Claude."}
          </span>
        </p>
      )}
      <div className="chips">
        {EXAMPLES.map((e) => <button key={e} onClick={() => send(e)} disabled={ask.isPending}>{e}</button>)}
      </div>
      {log.map((entry, i) => (
        <section key={i} className="exchange">
          <h2 className="section">{entry.question}</h2>
          <Card>
            <AnswerText text={entry.answer} />
            <p className="hint">Tools used: {entry.steps.join(", ") || "none"}</p>
          </Card>
          <Artifacts items={entry.artifacts} />
        </section>
      ))}
      {ask.isPending && <p className="state">Working…</p>}
      {ask.error && <p className="state error">{ask.error.message}</p>}
      <form className="ask" onSubmit={submit}>
        <input type="text" value={question} maxLength={2000} placeholder="Ask a question about the data" aria-label="Question" onChange={(e) => setQuestion(e.target.value)} />
        <button type="submit" disabled={ask.isPending}>Ask</button>
      </form>
    </>
  );
}
