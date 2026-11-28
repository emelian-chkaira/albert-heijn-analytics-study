// What the last change did to the week on screen. Stays in view while arranging offers.

import { eur, num } from "../../shared/lib/format";
import type { Week } from "./api";
import type { PlannerSettings } from "./useSettings";

function Change({ now, before, money = true }: { now: number; before: number | undefined; money?: boolean }) {
  const difference = before === undefined ? 0 : Math.round(now - before);
  if (!difference) return <small className="muted">no change</small>;
  const text = money ? eur(Math.abs(difference)) : num(Math.abs(difference));
  // More offers is neither good nor bad; more revenue or margin is good.
  return <small className={money ? (difference > 0 ? "good" : "bad") : "muted"}>{difference > 0 ? "▲" : "▼"} {text}</small>;
}

export function EffectBar({ week, before, budget, busy, planner }: {
  week: Week; before: Week | undefined; budget: number; busy: boolean; planner: PlannerSettings;
}) {
  const given = Math.max(-week.totals.own_margin, 0);
  const share = budget ? Math.min(given / budget, 1) : given ? 1 : 0;
  const over = given > budget + 0.5;
  return (
    <div className="effect-bar" aria-live="polite">
      <div><span>Offers</span><strong>{week.totals.items}</strong><Change now={week.totals.items} before={before?.totals.items} money={false} /></div>
      <div><span>Extra revenue</span><strong>{eur(week.totals.extra_revenue)}</strong><Change now={week.totals.extra_revenue} before={before?.totals.extra_revenue} /></div>
      <div><span>Net margin of picks</span><strong>{eur(week.totals.own_margin)}</strong><Change now={week.totals.own_margin} before={before?.totals.own_margin} /></div>
      <div className="budget">
        <span>Budget used</span>
        <strong className={over ? "bad" : ""}>{eur(given)} of {eur(budget)}</strong>
        <i className={over ? "meter over" : "meter"}><i style={{ width: `${share * 100}%` }} /></i>
      </div>
      <button type="button" onClick={planner.undo} disabled={!planner.canUndo}>↶ Undo</button>
      {busy && <small className="busy">Recalculating…</small>}
    </div>
  );
}
