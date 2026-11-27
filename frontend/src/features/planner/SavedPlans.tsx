// Keep a draft, compare it with what is on screen, load it again.

import { useState } from "react";

import { eur, longDate, num } from "../../shared/lib/format";
import { type Plan, type Totals, useDeletePlan, useSavedPlans, useSavePlan } from "./api";
import type { PlannerSettings } from "./useSettings";

export function SavedPlans({ planner, current }: { planner: PlannerSettings; current: Plan }) {
  const [name, setName] = useState("");
  const saved = useSavedPlans();
  const save = useSavePlan();
  const drop = useDeletePlan();

  const row = (label: string, weeks: number, totals: Totals) => (
    <>
      <td>{label}</td>
      <td className="right">{weeks}</td>
      <td className="right">{num(totals.items)}</td>
      <td className="right">{eur(totals.extra_revenue)}</td>
      <td className={`right ${totals.own_margin >= 0 ? "good" : "bad"}`}>{eur(totals.own_margin)}</td>
    </>
  );

  return (
    <section className="card">
      <h2>Compare and keep plans</h2>
      <form
        className="filters"
        onSubmit={(e) => {
          e.preventDefault();
          if (name.trim()) save.mutate({ name: name.trim(), settings: planner.settings! }, { onSuccess: () => setName("") });
        }}
      >
        <input type="text" value={name} maxLength={80} onChange={(e) => setName(e.target.value)} placeholder="Name this plan" aria-label="Plan name" />
        <button className="primary" disabled={!name.trim() || save.isPending}>Save plan</button>
      </form>
      {save.isError && <p className="state error">{save.error.message}</p>}
      <div className="table-wrap">
        <table className="compact-cells">
          <thead><tr><th>Plan</th><th className="right">Weeks</th><th className="right">Items</th><th className="right">Extra revenue</th><th className="right">Net margin of your picks</th><th /></tr></thead>
          <tbody>
            <tr className="selected">{row("On screen now", current.weeks.length, current.totals)}<td /></tr>
            {saved.data?.map((plan) => (
              <tr key={plan.id}>
                {row(`${plan.name} (${longDate(plan.created_at)})`, plan.settings.weeks, plan.totals)}
                <td className="right">
                  <button onClick={() => planner.replace(plan.settings)}>Load</button>{" "}
                  <button onClick={() => drop.mutate(plan.id)} aria-label={`Delete ${plan.name}`}>Delete</button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}
