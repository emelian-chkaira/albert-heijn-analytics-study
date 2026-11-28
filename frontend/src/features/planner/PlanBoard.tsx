// The planning table: the strategy, the weeks, the controls and the selected week.

import { useEffect, useRef, useState } from "react";

import { eur, num, pct, shortDate } from "../../shared/lib/format";
import { SpecChart } from "../../shared/ui/SpecChart";
import { Card, Kpi, Loaded } from "../../shared/ui/ui";
import { useMeta } from "../catalog";
import { weekRange } from "../flyer";
import { type Options, type Plan, usePlan } from "./api";
import { Controls } from "./Controls";
import { downloadPlan } from "./csv";
import { dropZone } from "./drag";
import { EffectBar } from "./EffectBar";
import { SavedPlans } from "./SavedPlans";
import { Strategies } from "./Strategies";
import type { PlannerSettings } from "./useSettings";
import { useSettled } from "./useSettled";
import { WeekDetail } from "./WeekDetail";

export function PlanBoard({ options, planner, selected, onSelect }: {
  options: Options; planner: PlannerSettings; selected: string; onSelect: (week: string) => void;
}) {
  const settings = useSettled(planner.settings!, 250);   // do not recompute on every slider step
  const plan = usePlan(settings);
  const meta = useMeta();
  // The draft before the latest one, so each change can show what it did.
  const latest = useRef<Plan>();
  const [before, setBefore] = useState<Plan>();
  useEffect(() => {
    if (!plan.data || plan.isPlaceholderData || plan.data === latest.current) return;
    setBefore(latest.current);
    latest.current = plan.data;
  }, [plan.data, plan.isPlaceholderData]);

  return (
    <>
    <Strategies planner={planner} />
    <div className="planner">
      <Controls planner={planner} events={options.events} maxWeeks={options.weeks.length} />
      <div className="planner-main">
        <Loaded query={plan}>
          {(p) => {
            const week = p.weeks.find((w) => w.week_start === selected) ?? p.weeks[0];
            const budget = settings.max_weekly_loss;
            const late = p.weeks.flatMap((w) => w.entries).filter((e) => e.order_late && (e.status === "picked" || e.status === "pinned")).length;
            return (
              <>
                <div className="kpi-grid">
                  <Kpi label={`Offers in ${p.weeks.length} flyers`} value={num(p.totals.items)}
                    note={`${p.totals.planned} were already on the calendar`} />
                  <Kpi label="Expected extra revenue" value={eur(p.totals.extra_revenue)} note={`${num(p.totals.extra_units)} extra units`} />
                  <Kpi label="Net margin of your picks" value={eur(p.totals.own_margin)}
                    note={`budget ${eur(-budget)} a week`} tone={p.totals.own_margin >= 0 ? "good" : "warn"} />
                  <Kpi label="Order dates passed" value={num(late)} note="items whose lead time is too long now" tone={late ? "bad" : "good"} />
                </div>

                <div className="row-between wrap">
                  <p className="muted small">Weeks are filled in order. Pick one, or drop an offer on it to move the offer there.</p>
                  <button onClick={() => downloadPlan(p)}>Download plan (CSV)</button>
                </div>
                <div className="timeline" role="tablist" aria-label="Planned weeks">
                  {p.weeks.map((w) => {
                    const own = -w.entries.filter((e) => e.status === "picked" || e.status === "pinned")
                      .reduce((sum, e) => sum + e.net_margin, 0);
                    const used = budget ? Math.min(Math.max(own, 0) / budget, 1) : 0;
                    return (
                      <button key={w.week_start} role="tab" aria-selected={w === week} className={w === week ? "on" : ""}
                        onClick={() => onSelect(w.week_start)}
                        {...dropZone(w !== week, (item) => {
                          if (item.from === "flyer") planner.move(item.week, w.week_start, item.product, item.discount);
                          else planner.pin(w.week_start, item.product, item.discount);
                        })}>
                        <strong>{weekRange(w.week_start)}</strong>
                        <span className="chips-mini">
                          {w.events.filter((e) => e.kind !== "season").slice(0, 3).map((e) => <i key={e.key} className={e.kind.replace(" ", "-")}>{e.name}</i>)}
                        </span>
                        <span>{w.totals.items} offers · {eur(w.totals.extra_revenue)}</span>
                        <span className="meter" title={`${pct(used)} of the weekly budget used`}><i style={{ width: `${used * 100}%` }} /></span>
                      </button>
                    );
                  })}
                </div>

                <EffectBar week={week} before={before?.weeks.find((w) => w.week_start === week.week_start)}
                  budget={budget} busy={plan.isFetching} planner={planner} />

                <Loaded query={meta}>
                  {(m) => (
                    <WeekDetail week={week} weeks={p.weeks.map((w) => w.week_start)} products={m.products} planner={planner}
                      budget={budget} next={week.week_start === options.weeks[0]} />
                  )}
                </Loaded>

                <Card title="Across the weeks" hint="Extra revenue and net margin of everything in each flyer, including promotions already on the calendar.">
                  <SpecChart spec={{
                    type: "chart", title: "", kind: "bar", x: "week", series: ["extra_revenue", "net_margin"], band: null,
                    data: p.weeks.map((w) => ({ week: shortDate(w.week_start), extra_revenue: w.totals.extra_revenue, net_margin: w.totals.net_margin })),
                  }} />
                </Card>

                <SavedPlans planner={planner} current={p} />
              </>
            );
          }}
        </Loaded>
      </div>
    </div>
    </>
  );
}
