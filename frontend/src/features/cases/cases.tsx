// The five cases: live figures in, a recommendation out. Wording follows the numbers, so a
// rebuilt dataset cannot leave a recommendation that contradicts its own evidence.

import { Bar, BarChart, CartesianGrid, Legend, Line, LineChart, ReferenceLine, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";

import { eur, MODEL_LABEL, num, pct } from "../../shared/lib/format";
import { short } from "../../shared/lib/measures";
import { Kpi, Loaded } from "../../shared/ui/ui";
import { useForecastMetrics, useHorizon, useOffers, usePromotions, useSegments, useTestSize } from "./api";
import type { CaseInfo } from "./catalogue";
import Layout from "./Layout";

const signedEur = (v: number) => `${v >= 0 ? "+" : "−"}${eur(Math.abs(v))}`;

function PromotionsCase({ info }: { info: CaseInfo }) {
  return (
    <Loaded query={usePromotions()}>
      {(p) => {
        const best = [...p.by_discount].sort((a, b) => b.margin_effect - a.margin_effect)[0];
        const loses = p.margin_effect < 0;
        return (
          <Layout info={info} content={{
            recommendation: loses
              ? `Do not treat promotions as profit makers. Default to the ${pct(best.discount)} discount, and give each flyer an explicit margin budget that buys store traffic.`
              : `Keep promoting, with ${pct(best.discount)} as the default discount.`,
            confidence: "Medium",
            why: "The pattern holds across hundreds of promotion weeks, but they were not randomly assigned, and effects on store visits are not measured.",
            kpis: (
              <div className="kpi-grid">
                <Kpi label="Promotion weeks measured" value={num(p.promotions)} />
                <Kpi label="Typical uplift" value={pct(p.uplift)} note="extra units, median" />
                <Kpi label="Earned extra margin" value={pct(p.paid_off_share)} note="share of promotion weeks" tone="bad" />
                <Kpi label="Total effect on margin" value={signedEur(p.margin_effect)} note={`revenue ${signedEur(p.revenue_effect)}`} tone={loses ? "bad" : "good"} />
              </div>
            ),
            evidence: (
              <>
                <p>Deeper discounts sell more units and change the margin per promotion week as follows.</p>
                <ResponsiveContainer width="100%" height={220}>
                  <BarChart data={p.by_discount.map((d) => ({ depth: pct(d.discount), margin: d.margin_effect }))} margin={{ left: 8 }}>
                    <CartesianGrid vertical={false} />
                    <XAxis dataKey="depth" />
                    <YAxis tickFormatter={(v: number) => `€${short(v)}`} width={56} />
                    <Tooltip formatter={(v: number) => [eur(v), "Average margin effect"]} cursor={{ fill: "var(--surface-2)" }} />
                    <ReferenceLine y={0} stroke="var(--muted)" />
                    <Bar isAnimationActive={false} dataKey="margin" fill="var(--seg-1)" maxBarSize={48} />
                  </BarChart>
                </ResponsiveContainer>
                <table>
                  <thead><tr><th>Discount</th><th className="right">Weeks</th><th className="right">Typical uplift</th><th className="right">Margin per week</th></tr></thead>
                  <tbody>
                    {p.by_discount.map((d) => (
                      <tr key={d.discount}><td>{pct(d.discount)}</td><td className="right">{num(d.promotions)}</td><td className="right">{pct(d.uplift)}</td><td className="right">{signedEur(d.margin_effect)}</td></tr>
                    ))}
                  </tbody>
                </table>
              </>
            ),
            limits: [
              "Sales are simulated, so the size of the uplift reflects the simulator's assumptions.",
              "A shopper who came for an offer and bought a full trolley is not credited to the offer.",
              "Products were not promoted at random, so comparisons between discount depths can be biased.",
            ],
            change: "Evidence from a randomised test that promoted weeks bring enough extra visits or basket value to cover the margin given away.",
            next: [
              "Pick comparable stores and randomise the discount depth for a few products.",
              "Measure total basket and visits, not only the promoted product.",
              "Review the flyer on net margin, with revenue shown next to it.",
            ],
          }} />
        );
      }}
    </Loaded>
  );
}

function OrderingCase({ info }: { info: CaseInfo }) {
  return (
    <Loaded query={useForecastMetrics()}>
      {({ metrics, report }) => {
        const overall = metrics.filter((m) => m.horizon === 0).sort((a, b) => a.wape - b.wape);
        const model = overall.find((m) => m.model === "model")!;
        const simple = overall.find((m) => m.model !== "model")!;
        const lastWeek = overall.find((m) => m.model === "naive_last_week")!;
        const wins = model.wape < simple.wape;
        const narrow = report.interval_coverage < report.interval_target - 0.02;
        return (
          <Layout info={info} content={{
            recommendation: wins
              ? `Yes. Order from the model's forecast${narrow ? ", and add safety stock beyond its 80% range for products that are costly to run out of" : ""}.`
              : "Not yet: a simple rule does as well, so use that.",
            confidence: wins ? "High" : "Low",
            why: wins
              ? `It removes ${pct(1 - model.wape / lastWeek.wape)} of the error of "same as last week" on weeks it never saw.`
              : "The model does not beat the simple rule on held-back weeks.",
            kpis: (
              <div className="kpi-grid">
                <Kpi label="Model error (WAPE)" value={pct(model.wape, 1)} note={`best simple rule ${pct(simple.wape, 1)}`} tone={wins ? "good" : "bad"} />
                <Kpi label="Bias" value={`${model.bias >= 0 ? "+" : ""}${pct(model.bias, 1)}`} note={model.bias > 0 ? "leans to over-ordering" : "leans to under-ordering"} />
                <Kpi label="Range coverage" value={pct(report.interval_coverage, 1)} note={`target ${pct(report.interval_target)}`} tone={narrow ? "warn" : "good"} />
              </div>
            ),
            evidence: (
              <table>
                <thead><tr><th>Method</th><th className="right">Error (WAPE)</th><th className="right">Bias</th></tr></thead>
                <tbody>
                  {overall.map((m) => (
                    <tr key={m.model} className={m.model === "model" ? "selected" : ""}>
                      <td>{MODEL_LABEL[m.model] ?? m.model}</td><td className="right">{pct(m.wape, 1)}</td>
                      <td className="right">{m.bias >= 0 ? "+" : ""}{pct(m.bias, 1)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            ),
            limits: [
              `An error of ${pct(model.wape)} is an average over all products; slow sellers are usually much worse.`,
              narrow ? "The 80% range is too narrow, so ordering to its top does not give the service level it suggests." : "Coverage was checked over one test period only.",
              "Sales are not demand: when a shelf was empty, the missed sales were never recorded.",
            ],
            change: "A rising error or bias in recent weeks, or a pilot showing no reduction in waste and empty shelves.",
            next: [
              "Pilot in a few stores against stores that order as before.",
              "Track empty shelves and waste, not only forecast error.",
              "Widen the ranges by calibrating them on recent errors.",
            ],
          }} />
        );
      }}
    </Loaded>
  );
}

function PlanningCase({ info }: { info: CaseInfo }) {
  return (
    <Loaded query={useHorizon()}>
      {({ accuracy }) => {
        const first = accuracy[0];
        const last = accuracy[accuracy.length - 1];
        const growth = (last.wape - first.wape) * 100;
        return (
          <Layout info={info} content={{
            recommendation: `Choose the products for the flyer up to ${last.weeks_ahead} weeks ahead, but confirm order quantities one or two weeks before.`,
            confidence: "Medium",
            why: `Error grows only ${growth.toFixed(1)} percentage points from 1 to ${last.weeks_ahead} weeks, measured on one 12-week period.`,
            kpis: (
              <div className="kpi-grid">
                <Kpi label="Error 1 week ahead" value={pct(first.wape, 1)} />
                <Kpi label={`Error ${last.weeks_ahead} weeks ahead`} value={pct(last.wape, 1)} />
                <Kpi label="Simple rule, same distance" value={pct(last.naive_wape, 1)} note="same as last week" />
              </div>
            ),
            evidence: (
              <ResponsiveContainer width="100%" height={240}>
                <LineChart data={accuracy.map((a) => ({ weeks: a.weeks_ahead, Model: a.wape * 100, "Simple rule": a.naive_wape * 100 }))} margin={{ left: 8, bottom: 16 }}>
                  <CartesianGrid vertical={false} />
                  <XAxis dataKey="weeks" label={{ value: "weeks ahead", position: "insideBottom", offset: -10 }} />
                  <YAxis tickFormatter={(v: number) => `${v}%`} width={44} domain={[0, "auto"]} />
                  <Tooltip formatter={(v: number) => `${v.toFixed(1)}%`} />
                  <Legend verticalAlign="top" />
                  <Line isAnimationActive={false} dataKey="Model" stroke="var(--seg-1)" strokeWidth={2.5} dot={false} />
                  <Line isAnimationActive={false} dataKey="Simple rule" stroke="var(--seg-2)" strokeWidth={2} dot={false} />
                </LineChart>
              </ResponsiveContainer>
            ),
            limits: [
              "One test period: a December or a heatwave may behave very differently.",
              "The backtest knows the planned promotions and calendar. Real plans change.",
              "Simulated demand is smoother than real demand.",
            ],
            change: "Backtests over several periods showing error rising sharply with distance around holidays.",
            next: [
              "Repeat the backtest starting from several different weeks.",
              "Freeze product choice early and quantities late.",
              "Compare planned with actual sales after every flyer.",
            ],
          }} />
        );
      }}
    </Loaded>
  );
}

function OffersCase({ info }: { info: CaseInfo }) {
  const offers = useOffers();
  const e = offers.data?.evaluation;
  const lift = e ? e.hit_rate_model / e.hit_rate_own_history_only - 1 : undefined;
  const size = useTestSize(e?.hit_rate_own_history_only, lift);
  return (
    <Loaded query={offers}>
      {({ evaluation: v }) => {
        const gain = (v.hit_rate_model - v.hit_rate_own_history_only) * 100;
        const small = gain < 3;
        const rows = [
          ["Model", v.hit_rate_model], ["Own purchase history only", v.hit_rate_own_history_only],
          ["Similar products only", v.hit_rate_similar_products_only], ["Segment favourites", v.hit_rate_segment_only],
          ["Most popular", v.hit_rate_most_popular], ["Random", v.hit_rate_random],
        ] as const;
        const enough = size.data && size.data.per_group * 2 <= v.customers_judged;
        return (
          <Layout info={info} content={{
            recommendation: small
              ? "Personalise, but start with the simple rule (what the shopper bought before). Add the model only if an A/B test shows it sells more."
              : "Personalise with the model, and confirm the extra sales with an A/B test.",
            confidence: "Medium",
            why: `The model scores ${gain.toFixed(1)} percentage points above the simple rule on hidden weeks, and ${((v.hit_rate_model - v.hit_rate_random) * 100).toFixed(0)} above random. Hit rate is not the same as extra sales.`,
            kpis: (
              <div className="kpi-grid">
                <Kpi label="Hit rate, model" value={pct(v.hit_rate_model, 1)} />
                <Kpi label="Hit rate, simple rule" value={pct(v.hit_rate_own_history_only, 1)} note="own history" />
                <Kpi label="Hit rate, random" value={pct(v.hit_rate_random, 1)} />
                <Kpi label="Sample size per group" value={size.data ? num(size.data.per_group) : "–"} note="to confirm the difference (80% power)" tone={enough ? "good" : "warn"} />
              </div>
            ),
            evidence: (
              <>
                <table>
                  <thead><tr><th>How products are chosen</th><th className="right">Hit rate</th></tr></thead>
                  <tbody>{rows.map(([name, rate]) => <tr key={name} className={name === "Model" ? "selected" : ""}><td>{name}</td><td className="right">{pct(rate, 1)}</td></tr>)}</tbody>
                </table>
                {size.data && (
                  <p>
                    Telling {pct(v.hit_rate_model, 1)} apart from {pct(v.hit_rate_own_history_only, 1)} takes about {num(size.data.per_group)} shoppers
                    per group. This study has {num(v.customers_judged)} shoppers in all, {enough ? "which is enough." : "which is too few, so the test would have to run longer or wider."}
                  </p>
                )}
              </>
            ),
            limits: [
              "A hit means the shopper bought it, perhaps without needing the discount. The offer's own effect is unmeasured.",
              "Shoppers are simulated with stable habits, which flatters the 'own history' rule.",
              "Offline scores cannot show whether new products are discovered.",
            ],
            change: "A randomised test where shoppers with model offers buy clearly more, in euros of margin, than shoppers with simple-rule offers.",
            next: [
              "Split shoppers at random: no offer, simple rule, model.",
              "Fix the sample size and the end date before starting.",
              "Judge on extra margin per shopper, not on redemption.",
            ],
          }} />
        );
      }}
    </Loaded>
  );
}

function SegmentsCase({ info }: { info: CaseInfo }) {
  return (
    <Loaded query={useSegments()}>
      {(g) => {
        const silhouette = g.silhouette_by_k[String(g.chosen_k)];
        const overlapping = silhouette < 0.5;
        const scores = Object.entries(g.silhouette_by_k).map(([k, score]) => ({ k, score }));
        return (
          <Layout info={info} content={{
            recommendation: overlapping
              ? `Yes for tone and content, no for hard rules. Use the ${g.chosen_k} groups to vary messages, and never to exclude a shopper from an offer.`
              : `Yes. The ${g.chosen_k} groups are clearly separate and can drive separate campaigns.`,
            confidence: "Medium",
            why: `Groups overlap (silhouette ${silhouette.toFixed(2)}), although they largely recover the simulated shopper types (adjusted Rand index ${g.adjusted_rand_index.toFixed(2)}).`,
            kpis: (
              <div className="kpi-grid">
                <Kpi label="Groups chosen" value={String(g.chosen_k)} />
                <Kpi label="Silhouette score" value={silhouette.toFixed(2)} note="1 = clearly separate" tone={overlapping ? "warn" : "good"} />
                <Kpi label="Adjusted Rand index" value={g.adjusted_rand_index.toFixed(2)} note="agreement with the true types" tone="good" />
              </div>
            ),
            evidence: (
              <>
                <p>Silhouette score for each number of groups. The differences between neighbouring choices are small.</p>
                <ResponsiveContainer width="100%" height={200}>
                  <BarChart data={scores} margin={{ left: 8 }}>
                    <CartesianGrid vertical={false} />
                    <XAxis dataKey="k" />
                    <YAxis width={44} />
                    <Tooltip formatter={(v: number) => [v.toFixed(3), "Silhouette"]} cursor={{ fill: "var(--surface-2)" }} />
                    <Bar isAnimationActive={false} dataKey="score" fill="var(--seg-1)" maxBarSize={40} />
                  </BarChart>
                </ResponsiveContainer>
              </>
            ),
            limits: [
              "Real shoppers have no 'true type' to check against. The high agreement is possible only because the data is simulated.",
              "Habits change; a group assignment goes out of date.",
              "A group description is an average that fits no single person exactly.",
            ],
            change: "Campaigns tailored per group performing no better than one campaign for everyone.",
            next: [
              "Test a tailored message against the general one inside each group.",
              "Re-run the grouping quarterly and watch how many shoppers switch.",
              "Name groups by behaviour, never by who the person is assumed to be.",
            ],
          }} />
        );
      }}
    </Loaded>
  );
}

export const VIEWS: Record<string, (props: { info: CaseInfo }) => JSX.Element> = {
  promotions: PromotionsCase, ordering: OrderingCase, planning: PlanningCase, offers: OffersCase, segments: SegmentsCase,
};
