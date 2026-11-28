// Step 1: say what the flyer is for. Each strategy is a set of priorities and a budget,
// and all four can be drafted side by side to see what each one trades away.

import { useQueries } from "@tanstack/react-query";
import { useState } from "react";

import { postJson } from "../../shared/api/client";
import { eur } from "../../shared/lib/format";
import { SpecChart } from "../../shared/ui/SpecChart";
import type { Plan, Settings } from "./api";
import type { PlannerSettings } from "./useSettings";
import { useSettled } from "./useSettled";

const PRESETS: { name: string; goal: string; values: Partial<Settings> }[] = [
  { name: "Balanced", goal: "Earn a little on everything",
    values: { weight_margin: 1, weight_revenue: 0.4, weight_volume: 0.4, weight_stock: 0.5, weight_events: 0.6, max_weekly_loss: 600 } },
  { name: "Protect margin", goal: "Give away as little as possible",
    values: { weight_margin: 1, weight_revenue: 0.1, weight_volume: 0, weight_stock: 0.3, weight_events: 0.3, max_weekly_loss: 250 } },
  { name: "Win traffic", goal: "Sell more units, accept lower margin",
    values: { weight_margin: 0.3, weight_revenue: 0.8, weight_volume: 1, weight_stock: 0.2, weight_events: 0.5, max_weekly_loss: 1500 } },
  { name: "Clear stock", goal: "Move what is piling up",
    values: { weight_margin: 0.5, weight_revenue: 0.3, weight_volume: 0.6, weight_stock: 1, weight_events: 0.2, max_weekly_loss: 900 } },
];

const matches = (settings: Settings, values: Partial<Settings>) =>
  Object.entries(values).every(([key, value]) => settings[key as keyof Settings] === value);

export function Strategies({ planner }: { planner: PlannerSettings }) {
  const [compare, setCompare] = useState(false);
  const settings = planner.settings!;
  const settled = useSettled(settings, 600);   // four drafts are not redone on every slider step
  const drafts = useQueries({
    queries: PRESETS.map((preset) => {
      const body = { ...settled, ...preset.values };
      return {
        queryKey: ["planner", "plan", body],   // shared with the board, so a chosen strategy is already drafted
        queryFn: () => postJson<Plan>("/api/planner/plan", body),
        enabled: compare,
      };
    }),
  });
  const ready = drafts.every((d) => d.data);
  const failed = drafts.find((d) => d.error)?.error;

  return (
    <section className="strategies" aria-label="Strategy">
      <header className="step-head">
        <b>1</b>
        <div><h2>Choose what this flyer is for</h2><p className="hint">The draft below changes as soon as you pick one.</p></div>
        <button type="button" aria-expanded={compare} onClick={() => setCompare(!compare)}>
          {compare ? "Hide comparison" : "Compare all four"}
        </button>
      </header>
      <div className="strategy-cards">
        {PRESETS.map((preset) => {
          const on = matches(settings, preset.values);
          return (
            <button key={preset.name} type="button" aria-pressed={on} className={on ? "on" : ""}
              onClick={() => planner.apply(preset.values)}>
              <strong>{preset.name}</strong>
              <span>{preset.goal}</span>
              <small>Budget {eur(preset.values.max_weekly_loss!)} a week</small>
            </button>
          );
        })}
      </div>
      {compare && (
        <div className="card">
          {failed ? <p className="state error">{failed.message}</p> : !ready ? <p className="state">Drafting four plans…</p> : (
            <>
              <p className="hint">
                The same {settings.weeks} weeks drafted four ways. Net margin below zero is margin given up; the question is
                whether the extra revenue is worth it.
              </p>
              <SpecChart spec={{
                type: "chart", title: "", kind: "bar", x: "strategy", series: ["extra_revenue", "net_margin"], band: null,
                data: drafts.map((d, i) => ({
                  strategy: PRESETS[i].name, extra_revenue: d.data!.totals.extra_revenue, net_margin: d.data!.totals.own_margin,
                })),
              }} />
              <div className="table-wrap">
                <table className="compact-cells">
                  <thead><tr><th>Strategy</th><th className="right">Offers</th><th className="right">Extra revenue</th><th className="right">Net margin of picks</th></tr></thead>
                  <tbody>
                    {drafts.map((d, i) => (
                      <tr key={PRESETS[i].name} className={matches(settings, PRESETS[i].values) ? "selected" : ""}>
                        <td>{PRESETS[i].name}</td>
                        <td className="right">{d.data!.totals.items}</td>
                        <td className="right">{eur(d.data!.totals.extra_revenue)}</td>
                        <td className={`right ${d.data!.totals.own_margin >= 0 ? "good" : "bad"}`}>{eur(d.data!.totals.own_margin)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </>
          )}
        </div>
      )}
    </section>
  );
}
