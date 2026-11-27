// What past promotions really did, and how far the forecast can be trusted.

import { eur, num, pct, signedPct } from "../../shared/lib/format";
import { SpecChart } from "../../shared/ui/SpecChart";
import { Card, Kpi, Loaded } from "../../shared/ui/ui";
import { type Options, type Review, useReview } from "./api";
import type { PlannerSettings } from "./useSettings";

const bar = (x: string, series: string[], data: Record<string, string | number>[]) =>
  ({ type: "chart" as const, title: "", kind: "bar" as const, x, series, band: null, data });

function ProductTable({ title, rows }: { title: string; rows: Review["best"] }) {
  return (
    <Card title={title}>
      <div className="table-wrap">
        <table className="compact-cells">
          <thead><tr><th>Product</th><th className="right">Times</th><th className="right">Typical uplift</th><th className="right">Margin effect</th></tr></thead>
          <tbody>
            {rows.map((r) => (
              <tr key={r.name}>
                <td>{r.name}</td>
                <td className="right">{r.promotions}</td>
                <td className="right">{signedPct(r.uplift, 0)}</td>
                <td className={`right ${r.margin_effect >= 0 ? "good" : "bad"}`}>{eur(r.margin_effect)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </Card>
  );
}

export function Analytics({ options, planner }: { options: Options; planner: PlannerSettings }) {
  const review = useReview();
  return (
    <Loaded query={review}>
      {(r) => (
        <>
          <div className="kpi-grid">
            <Kpi label="Promotion weeks measured" value={num(r.promotions)} note="one product in one week" />
            <Kpi label="Earned extra margin" value={pct(r.paid_off_share)} note="share of promotion weeks" tone="warn" />
            <Kpi label="Typical uplift" value={signedPct(r.uplift, 0)} note="units against quiet weeks" />
            <Kpi label="Total effect" value={eur(r.margin_effect)} note={`margin, for ${eur(r.revenue_effect)} extra revenue`} tone="bad" />
          </div>

          <div className="grid-2">
            <Card title="Deeper discounts" hint="Uplift in percent for each discount level (median).">
              <SpecChart spec={bar("discount", ["uplift_pct"], r.by_discount.map((d) => ({ discount: pct(d.discount), uplift_pct: Math.round(d.uplift * 100) })))} />
            </Card>
            <Card title="What they cost" hint="Average margin effect of one promotion week, in euros.">
              <SpecChart spec={bar("discount", ["margin_effect"], r.by_discount.map((d) => ({ discount: pct(d.discount), margin_effect: Math.round(d.margin_effect) })))} />
            </Card>
          </div>
          <div className="grid-2">
            <Card title="By category" hint="Average margin effect of one promotion week.">
              <SpecChart spec={bar("category", ["margin_effect"], r.by_category.map((c) => ({ category: c.category, margin_effect: Math.round(c.margin_effect) })))} />
            </Card>
            <Card title="Through the year" hint="Typical uplift in percent by month.">
              <SpecChart spec={{ ...bar("month", ["uplift_pct"], r.by_month.map((m) => ({ month: m.month, uplift_pct: Math.round(m.uplift * 100) }))), kind: "line" }} />
            </Card>
          </div>
          <div className="grid-2">
            <ProductTable title="Cheapest to promote" rows={r.best} />
            <ProductTable title="Most expensive to promote" rows={r.worst} />
          </div>

          <Card title="Hidden costs, measured" hint="Compared with the same products in weeks without a promotion.">
            <dl className="stats">
              <div><dt>Week after a promotion</dt><dd>{signedPct(r.dip)}</dd></div>
              <div><dt>Other products of the category</dt><dd>{signedPct(r.cannibalisation)}</dd></div>
            </dl>
            <p className="muted small">
              Both are close to zero because the simulated shoppers neither stock up nor switch. Real shops usually see
              both, so the planner assumes some by default. You can plan with the measured values instead.
            </p>
            <button
              onClick={() => planner.change({
                cannibalisation: Math.round(Math.max(-r.cannibalisation, 0) * 100) / 100,
                pull_forward: Math.round(Math.max(-r.dip, 0) * 100) / 100,
              })}
            >
              Use the measured values
            </button>
            <span className="muted small"> Now: {pct(planner.settings!.cannibalisation)} and {pct(planner.settings!.pull_forward)}.</span>
          </Card>

          <Card title="How far ahead can we trust the forecast?" hint="Error (WAPE, percent) on the last 12 weeks, by weeks ahead. Lower is better.">
            <SpecChart spec={{
              type: "chart", title: "", kind: "line", x: "weeks_ahead", series: ["model", "same_as_last_week"], band: null,
              data: options.accuracy.map((a) => ({ weeks_ahead: String(a.weeks_ahead), model: Math.round(a.wape * 1000) / 10, same_as_last_week: Math.round(a.naive_wape * 1000) / 10 })),
            }} />
          </Card>
        </>
      )}
    </Loaded>
  );
}
