// The home page: what this is, the six steps, and where to start.

import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";

import { request } from "../../shared/api/client";
import { pct } from "../../shared/lib/format";
import { Kpi } from "../../shared/ui/ui";
import { STAGES } from "./stages";
import "./journey.css";

const useJson = <T,>(key: string, path: string) =>
  useQuery({ queryKey: ["cases", key], queryFn: () => request<T>(path) }).data;

export default function JourneyPage({ onTour }: { onTour: () => void }) {
  // Same keys as the case studies, so each figure is fetched once.
  const forecast = useJson<{ metrics: { model: string; horizon: number; wape: number }[] }>("forecast", "/api/forecast/metrics");
  const promotions = useJson<{ paid_off_share: number; promotions: number }>("promotions", "/api/planner/promotions");
  const offers = useJson<{ evaluation: Record<string, number> }>("offers", "/api/offers/summary");
  const error = (model: string) => forecast?.metrics.find((m) => m.horizon === 0 && m.model === model)?.wape;
  const [model, naive] = [error("model"), error("naive_last_week")];
  const o = offers?.evaluation;

  return (
    <>
      <header className="home-hero">
        <h1>From a business question to a decision you can defend</h1>
        <p>
          <b>A learning project to learn statistics, forecasting and analytics through real retail use cases.</b>{" "}
          It is built on real store and product data from open sources, with simulated shoppers and sales, and every
          method is explained where it is used. Not affiliated with Albert Heijn.
        </p>
        <div className="home-actions">
          <Link className="primary" to="/cases">Read a case study</Link>
          <Link to="/workbench">Analyse your own CSV</Link>
          <button type="button" onClick={onTour}>Take the tour</button>
        </div>
      </header>

      <ol className="steps">
        {STAGES.map((s) => (
          <li key={s.id}>
            <header>
              <b>{s.number}</b>
              <div><h2>{s.name}</h2><small>{s.asks}</small></div>
            </header>
            <p>{s.work}</p>
            <ul>
              {s.pages.map((p) => <li key={p.to}><Link to={p.to}>{p.label}</Link> <span>· {p.about}</span></li>)}
            </ul>
          </li>
        ))}
      </ol>

      <h2 className="section">Three things the study found</h2>
      <div className="kpi-grid">
        <Kpi label="Forecast error (WAPE)" value={model !== undefined ? pct(model, 1) : "…"}
          note={naive !== undefined ? `"same as last week" gives ${pct(naive, 1)}` : undefined} tone="good" />
        <Kpi label="Promotions that earned extra margin" value={promotions ? pct(promotions.paid_off_share) : "…"}
          note={promotions ? `of ${promotions.promotions} promotion weeks` : undefined} tone="bad" />
        <Kpi label="Hit rate of model offers" value={o ? pct(o.hit_rate_model, 1) : "…"}
          note={o ? `a simple rule already reaches ${pct(o.hit_rate_own_history_only, 1)}` : undefined} tone="warn" />
      </div>
      <p className="hint">
        These describe simulated sales: they show that the methods work and how to read them, not how Albert Heijn performs.
      </p>
    </>
  );
}
