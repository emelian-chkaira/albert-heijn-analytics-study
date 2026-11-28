// Everything the planner can turn: priorities, rules, assumptions and year events.

import { useState } from "react";

import { eur, pct } from "../../shared/lib/format";
import type { PlanEvent, Settings } from "./api";
import type { PlannerSettings } from "./useSettings";

type NumberKey = {
  [K in keyof Settings]: Settings[K] extends number ? K : never;
}[keyof Settings];

function Slider({ label, hint, value, min, max, step, show, onChange }: {
  label: string; hint?: string; value: number; min: number; max: number; step: number;
  show: (v: number) => string; onChange: (v: number) => void;
}) {
  return (
    <label className="slider">
      <span>{label}<b>{show(value)}</b></span>
      <input type="range" min={min} max={max} step={step} value={value} onChange={(e) => onChange(Number(e.target.value))} />
      {hint && <small>{hint}</small>}
    </label>
  );
}

export function Controls({ planner, events, maxWeeks }: {
  planner: PlannerSettings; events: PlanEvent[]; maxWeeks: number;
}) {
  const [open, setOpen] = useState(false);   // only matters on narrow screens
  const s = planner.settings!;
  const slider = (key: NumberKey, label: string, min: number, max: number, step: number,
    show: (v: number) => string = String, hint?: string) => (
    <Slider label={label} hint={hint} value={s[key]} min={min} max={max} step={step} show={show}
      onChange={(v) => planner.change({ [key]: v })} />
  );
  const weight = (v: number) => `${Math.round(v * 10)}/10`;
  const adjustable = events.filter((e, i) => e.lift > 0 && events.findIndex((x) => x.key === e.key) === i);

  return (
    <aside className={open ? "controls open" : "controls"}>
      <button className="controls-toggle" aria-expanded={open} onClick={() => setOpen(!open)}>
        {open ? "Hide settings" : "Fine-tune: priorities, rules and assumptions"}
      </button>
      <h3>Fine-tune</h3>
      <details open>
        <summary>Priorities</summary>
        {slider("weight_margin", "Margin", 0, 1, 0.1, weight)}
        {slider("weight_revenue", "Revenue", 0, 1, 0.1, weight)}
        {slider("weight_volume", "Units and traffic", 0, 1, 0.1, weight)}
        {slider("weight_stock", "Clear surplus stock", 0, 1, 0.1, weight)}
        {slider("weight_events", "Fit year events", 0, 1, 0.1, weight)}
      </details>

      <details open>
        <summary>Rules</summary>
        {slider("weeks", "Weeks ahead", 1, maxWeeks, 1)}
        {slider("size", "New offers a week", 4, 24, 1, String, "Calendar promotions come on top.")}
        {slider("max_per_category", "Most per category", 1, 8, 1)}
        {slider("cooldown_weeks", "Weeks before a product returns", 0, 8, 1)}
        {slider("max_weekly_loss", "Promotion budget a week", 0, 3000, 50, eur, "Net margin you are willing to give up.")}
      </details>

      <details>
        <summary>Assumptions</summary>
        <p className="muted small">Not measurable in this simulated data, but real in shops. Set to 0 to ignore.</p>
        {slider("cannibalisation", "Sales taken from other products", 0, 0.6, 0.05, (v) => pct(v))}
        {slider("pull_forward", "Sales borrowed from later weeks", 0, 0.6, 0.05, (v) => pct(v))}
        {slider("lead_days_fresh", "Order lead time, fresh (days)", 0, 14, 1)}
        {slider("lead_days_other", "Order lead time, other (days)", 0, 42, 1)}
      </details>

      <details>
        <summary>Event demand boosts</summary>
        <p className="muted small">Your estimate of extra demand, on top of the forecast.</p>
        {adjustable.map((e) => (
          <Slider key={e.key} label={e.name} value={s.event_lifts[e.key] ?? e.lift} min={0} max={0.8} step={0.05}
            show={(v) => `+${pct(v)}`} onChange={(v) => planner.change({ event_lifts: { ...s.event_lifts, [e.key]: v } })} />
        ))}
      </details>

      <button onClick={planner.reset}>Reset everything</button>
    </aside>
  );
}
