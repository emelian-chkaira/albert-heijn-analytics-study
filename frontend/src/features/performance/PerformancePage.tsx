import { useState } from "react";
import { Bar, BarChart, CartesianGrid, Cell, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";

import { download } from "../../shared/api/client";
import { longDate } from "../../shared/lib/format";
import { change, formatMeasure, short } from "../../shared/lib/measures";
import { Badge, Card, Kpi, Loaded, PageHeader, Select } from "../../shared/ui/ui";
import { modelName, type Review, useOptions, useReview } from "../outlook/api";

const tone = (v: number | null) => (v === null ? undefined : v >= 0 ? "good" : "bad");

function Headline({ review }: { review: Review }) {
  const full = review.quarters.filter((q) => q.complete);
  const last = full[full.length - 1];
  if (!last) return null;
  return (
    <div className="kpi-grid">
      <Kpi label={`${review.label}, ${last.quarter}`} value={formatMeasure(last.value, review.unit)} note="latest complete quarter" />
      <Kpi label="Quarter on quarter" value={change(last.qoq_pct)} note="against the quarter before" tone={tone(last.qoq_pct)} />
      <Kpi label="Year on year" value={change(last.yoy_pct)} note="against the same quarter last year" tone={tone(last.yoy_pct)} />
      {review.projection.map((p) => (
        <Kpi
          key={p.quarter}
          label={`Expected ${p.quarter}`}
          value={formatMeasure(p.expected, review.unit)}
          note={`${formatMeasure(p.low, review.unit)} to ${formatMeasure(p.high, review.unit)}`}
        />
      ))}
    </div>
  );
}

function QuarterCard({ review }: { review: Review }) {
  return (
    <Card title={`${review.label} per quarter`} hint="Faded bars are quarters the data only partly covers; they get no growth rate.">
      <ResponsiveContainer width="100%" height={260}>
        <BarChart data={review.quarters}>
          <CartesianGrid stroke="var(--line)" vertical={false} />
          <XAxis dataKey="quarter" />
          <YAxis tickFormatter={short} width={56} />
          <Tooltip
            formatter={(v: number) => [formatMeasure(v, review.unit), review.label]}
            contentStyle={{ background: "var(--surface)", border: "1px solid var(--line)", borderRadius: 10 }}
          />
          <Bar isAnimationActive={false} dataKey="value" radius={[4, 4, 0, 0]}>
            {review.quarters.map((q) => <Cell key={q.quarter} fill="var(--accent)" fillOpacity={q.complete ? 1 : 0.35} />)}
          </Bar>
        </BarChart>
      </ResponsiveContainer>
      <div className="table-wrap">
        <table>
          <thead>
            <tr><th>Quarter</th><th className="right">{review.label}</th><th className="right">Quarter on quarter</th><th className="right">Year on year</th><th>Coverage</th></tr>
          </thead>
          <tbody>
            {review.quarters.map((q) => (
              <tr key={q.quarter}>
                <td>{q.quarter}</td>
                <td className="right">{formatMeasure(q.value, review.unit)}</td>
                <td className={`right ${tone(q.qoq_pct) ?? ""}`}>{change(q.qoq_pct)}</td>
                <td className={`right ${tone(q.yoy_pct) ?? ""}`}>{change(q.yoy_pct)}</td>
                <td>{q.complete ? "complete" : <Badge tone="warn">{q.days_covered_pct}% of days</Badge>}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </Card>
  );
}

function GroupCard({ review, split }: { review: Review; split: string }) {
  const complete = review.quarters.filter((q) => q.complete);
  const latest = complete[complete.length - 1]?.quarter;
  return (
    <Card title={`By ${split} in ${latest}`}>
      <div className="table-wrap tall">
        <table>
          <thead>
            <tr><th>{split}</th><th className="right">{review.label}</th><th className="right">Quarter on quarter</th><th className="right">Year on year</th></tr>
          </thead>
          <tbody>
            {review.groups.map((g) => {
              const q = g.quarters.find((x) => x.quarter === latest);
              return (
                <tr key={g.group}>
                  <td>{g.group}</td>
                  <td className="right">{formatMeasure(q?.value, review.unit)}</td>
                  <td className={`right ${tone(q?.qoq_pct ?? null) ?? ""}`}>{change(q?.qoq_pct)}</td>
                  <td className={`right ${tone(q?.yoy_pct ?? null) ?? ""}`}>{change(q?.yoy_pct)}</td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </Card>
  );
}

export default function PerformancePage() {
  const options = useOptions();
  const [metric, setMetric] = useState("revenue");
  const [split, setSplit] = useState("category");
  const review = useReview(metric, split);
  const [error, setError] = useState("");

  return (
    <>
      <PageHeader title="Quarterly performance">
        Growth against the last quarter and the same quarter last year, with what to expect next.
      </PageHeader>
      <div className="filters">
        <Select label="Measure" value={metric} onChange={setMetric}>
          {options.data?.metrics.map((m) => <option key={m.key} value={m.key}>{m.label}</option>)}
        </Select>
        <Select label="Split by" value={split} onChange={setSplit}>
          {options.data?.splits.map((s) => <option key={s} value={s}>{s}</option>)}
        </Select>
        <button onClick={() => download("/api/briefing.pdf", "business-briefing.pdf").then(() => setError(""), (e: Error) => setError(e.message))}>
          Download PDF briefing
        </button>
      </div>
      {error && <p className="state error">{error}</p>}
      <Loaded query={review}>
        {(data) => (
          <>
            <Headline review={data} />
            <QuarterCard review={data} />
            {data.groups.length > 0 && <GroupCard review={data} split={split} />}
            <p className="hint">
              Data from {longDate(data.data_from)} to {longDate(data.data_to)}.{" "}
              {data.projection_method &&
                `Projection: actual days so far plus the ${modelName(data.projection_method.model)} forecast (backtest error ${data.projection_method.wape_pct.toFixed(1)}%). `}
              {data.note} Receipts are simulated: much of the 2025 growth comes from simulated shoppers
              who join during the first 60% of the period.
            </p>
          </>
        )}
      </Loaded>
    </>
  );
}
