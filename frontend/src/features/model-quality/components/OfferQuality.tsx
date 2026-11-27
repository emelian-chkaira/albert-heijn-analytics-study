import { Bar, BarChart, Cell, LabelList, ResponsiveContainer, XAxis, YAxis } from "recharts";

import { num, pct } from "../../../shared/lib/format";
import { Card } from "../../../shared/ui/ui";
import type { OfferSummary } from "../api";

const STRATEGY_LABEL: Record<string, string> = {
  hit_rate_model: "Learned model (used here)",
  hit_rate_blend: "Hand-weighted blend",
  hit_rate_own_history_only: "Own history only",
  hit_rate_similar_products_only: "Similar products only",
  hit_rate_segment_only: "Segment popularity only",
  hit_rate_most_popular: "Most popular products",
  hit_rate_random: "Random products",
};

export function OfferQuality({ summary }: { summary: OfferSummary }) {
  const rates = Object.entries(STRATEGY_LABEL)
    .filter(([key]) => key in summary.evaluation)
    .map(([key, label]) => ({ label, rate: summary.evaluation[key], ours: key === "hit_rate_model" }));

  return (
    <>
      <h2 className="section">Personalised offers</h2>
      <Card
        title="Do customers buy what we recommend?"
        hint={`Offline test: the last ${summary.evaluation.holdout_weeks} weeks were hidden, 3 products outside each customer's current basket were recommended, and a hit means the customer bought at least one of them in the hidden weeks. ${num(summary.evaluation.customers_judged)} customers judged. This shows the ranking finds real interest; the effect of the discount itself needs a live A/B test.`}
      >
        <ResponsiveContainer width="100%" height={240}>
          <BarChart data={rates} layout="vertical" margin={{ top: 0, right: 56, bottom: 0, left: 8 }}>
            <XAxis type="number" hide />
            <YAxis type="category" dataKey="label" width={190} tickLine={false} axisLine={false} />
            <Bar dataKey="rate" radius={[0, 2, 2, 0]} isAnimationActive={false}>
              {rates.map((r) => <Cell key={r.label} fill={r.ours ? "var(--accent)" : "var(--muted-soft)"} />)}
              <LabelList dataKey="rate" position="right" formatter={(v: number) => pct(v, 1)} />
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      </Card>
    </>
  );
}
