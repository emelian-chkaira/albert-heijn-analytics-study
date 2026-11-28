// Would an offer really change what shoppers buy? Size the test, then watch what chance can do.

import { useState } from "react";

import { num, pct } from "../../shared/lib/format";
import { SpecChart } from "../../shared/ui/SpecChart";
import { Card, Kpi, Loaded, PageHeader, Select } from "../../shared/ui/ui";
import { type Baselines, useBaselines, useSize } from "./api";
import { Simulator } from "./Simulator";

function Planner({ data }: { data: Baselines }) {
  const popular = [...data.products].sort((a, b) => b.share - a.share)[0];
  const [productId, setProductId] = useState(popular.product_id);
  const [lift, setLift] = useState(0.3);
  const [alpha, setAlpha] = useState(0.05);
  const [power, setPower] = useState(0.8);
  const product = data.products.find((p) => p.product_id === productId) ?? popular;
  const baseline = Math.round(product.share * 10000) / 10000;
  const size = useSize({ baseline, lift, alpha, power });

  return (
    <>
      <Card title="1. How many shoppers do we need?"
        hint={`Group A shops as usual, group B gets an offer. Shares come from the last ${data.weeks} weeks of receipts.`}>
        <div className="filters">
          <Select label="Product" value={productId} onChange={(v) => setProductId(Number(v))}>
            {data.products.map((p) => <option key={p.product_id} value={p.product_id}>{p.name} ({pct(p.share, 1)} buy it)</option>)}
          </Select>
          <label className="field grow" data-tour="effect">
            <span>Smallest effect worth finding: +{pct(lift)}</span>
            <input type="range" min={0.05} max={1} step={0.05} value={lift} onChange={(e) => setLift(Number(e.target.value))} />
          </label>
          <Select label="False alarms accepted" value={alpha} onChange={(v) => setAlpha(Number(v))}>
            <option value={0.1}>10%</option><option value={0.05}>5%</option><option value={0.01}>1%</option>
          </Select>
          <Select label="Chance to find it (power)" value={power} onChange={(v) => setPower(Number(v))}>
            <option value={0.7}>70%</option><option value={0.8}>80%</option><option value={0.9}>90%</option>
          </Select>
        </div>
        <Loaded query={size}>
          {(s) => {
            const share = s.total / data.weekly_shoppers;
            return (
              <>
                <div className="kpi-grid">
                  <Kpi label="Shoppers per group" value={num(s.per_group)} note={`${num(s.total)} in total`} />
                  <Kpi label="Share who buy" value={`${pct(s.rate_a, 1)} → ${pct(s.rate_b, 1)}`} note="without and with the offer" />
                  <Kpi label="Of one week's shoppers" value={pct(share)} tone={share > 1 ? "bad" : "good"}
                    note={share > 1 ? "more than visit in a week: look for a bigger effect" : `about ${num(data.weekly_shoppers)} shop in a week`} />
                </div>
                <SpecChart height={220} spec={{
                  type: "chart", title: "Chance of finding the effect, by shoppers per group (percent)", kind: "line",
                  x: "per_group", series: ["power"], band: null,
                  data: s.curve.map((c) => ({ per_group: num(c.per_group), power: Math.round(c.power * 100) })),
                }} />
              </>
            );
          }}
        </Loaded>
      </Card>

      {size.data && <Simulator baseline={baseline} alpha={alpha} suggested={size.data.per_group} hoped={lift} />}

      <Card title="Reading the result">
        <ul className="plain-list">
          <li><strong>Decide the size before you start.</strong> A test that is too small usually shows nothing, even when the offer works.</li>
          <li><strong>Do not stop at the first good-looking day.</strong> Checking again and again gives chance more tries.</li>
          <li><strong>"Not significant" does not mean "no effect".</strong> Look at the range around the difference.</li>
          <li><strong>Significant does not mean worthwhile.</strong> Check the margin in the Flyer planner.</li>
        </ul>
      </Card>
    </>
  );
}

export default function ExperimentsPage() {
  const baselines = useBaselines();
  return (
    <>
      <PageHeader title="A/B experiments">
        Hypothesis testing on a real retail question: does an offer change how many shoppers buy a product?
      </PageHeader>
      <Loaded query={baselines}>{(data) => <Planner data={data} />}</Loaded>
    </>
  );
}
