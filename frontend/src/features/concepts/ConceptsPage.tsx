// Six ideas that decide whether an analysis can be trusted, each as something to play with.

import { useSearchParams } from "react-router-dom";

import { PageHeader } from "../../shared/ui/ui";
import { IntervalSimulator } from "./Intervals";
import { MultipleSimulator } from "./Multiple";
import { OutlierSimulator } from "./Outliers";
import { ReboundSimulator } from "./Rebound";
import { SamplingSimulator } from "./Sampling";
import { SimpsonSimulator } from "./Simpson";
import "./concepts.css";

const CONCEPTS = [
  { id: "sampling", name: "Sampling", title: "Why averages behave better than single values", Run: SamplingSimulator },
  { id: "intervals", name: "Confidence intervals", title: "What does “95% confident” promise?", Run: IntervalSimulator },
  { id: "multiple", name: "Multiple testing", title: "Test enough things and something will “work”", Run: MultipleSimulator },
  { id: "rebound", name: "Regression to the mean", title: "Why the worst performers improve by themselves", Run: ReboundSimulator },
  { id: "simpson", name: "Simpson's paradox", title: "Better in every group, worse in total", Run: SimpsonSimulator },
  { id: "outliers", name: "Mean and median", title: "One large value, two different “typical” baskets", Run: OutlierSimulator },
];

export default function ConceptsPage() {
  const [params, setParams] = useSearchParams();
  const concept = CONCEPTS.find((c) => c.id === params.get("c")) ?? CONCEPTS[0];
  return (
    <>
      <PageHeader title="Concept simulators">
        Six ideas that decide whether a result can be trusted. All numbers are simulated in your browser, so the truth
        is known and you can see how often the data hides it.
      </PageHeader>
      <div className="tabs" role="tablist" aria-label="Concept">
        {CONCEPTS.map((c) => (
          <button key={c.id} role="tab" aria-selected={c === concept} className={c === concept ? "on" : ""}
            onClick={() => setParams({ c: c.id }, { replace: true })}>
            {c.name}
          </button>
        ))}
      </div>
      <section className="card concept" key={concept.id}>
        <h2>{concept.title}</h2>
        <concept.Run />
      </section>
    </>
  );
}
