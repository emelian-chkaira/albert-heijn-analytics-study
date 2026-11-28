// Run the experiment thousands of times with made-up shoppers whose truth we choose.

import { useState } from "react";

import { num, pct } from "../../shared/lib/format";
import { SpecChart } from "../../shared/ui/SpecChart";
import { Card, Kpi } from "../../shared/ui/ui";
import { useSimulation } from "./api";

const RUNS = 2000;
const points = (v: number) => `${v >= 0 ? "+" : ""}${(v * 100).toFixed(1)}`;

export function Simulator({ baseline, alpha, suggested, hoped }: {
  baseline: number; alpha: number; suggested: number; hoped: number;
}) {
  const [truth, setTruth] = useState(0);
  const [looks, setLooks] = useState(1);
  const [size, setSize] = useState<number>();
  const [seed, setSeed] = useState(1);
  const simulation = useSimulation();
  const perGroup = Math.min(Math.max(size ?? suggested, 20), 500_000);

  const run = () => {
    simulation.mutate({ baseline, lift: truth, alpha, per_group: perGroup, runs: RUNS, looks, seed });
    setSeed((s) => s + 1);   // the next click draws new shoppers
  };
  const s = simulation.data;

  return (
    <Card title="2. What can chance alone do?"
      hint="Choose what is really true, then let 2,000 experiments try to discover it.">
      <div className="filters">
        <label className="field grow">
          <span>True effect of the offer: {truth === 0 ? "nothing at all" : `+${pct(truth)}`}</span>
          <input type="range" min={0} max={1} step={0.05} value={truth} onChange={(e) => setTruth(Number(e.target.value))} />
        </label>
        <label className="field">
          <span>Shoppers per group</span>
          <input type="number" min={20} max={500000} value={size ?? suggested} onChange={(e) => setSize(Number(e.target.value) || undefined)} />
        </label>
        <label className="field grow">
          <span>Times you check the result: {looks}</span>
          <input type="range" min={1} max={20} step={1} value={looks} onChange={(e) => setLooks(Number(e.target.value))} />
        </label>
        <button className="primary" data-tour="run" onClick={run} disabled={simulation.isPending}>
          {simulation.isPending ? "Running…" : `Run ${num(RUNS)} experiments`}
        </button>
      </div>
      <div className="chips" role="group" aria-label="Try these">
        <button onClick={() => { setTruth(0); setLooks(1); }}>An offer that does nothing</button>
        <button data-tour="peek" onClick={() => { setTruth(0); setLooks(10); }}>Nothing, but peek 10 times</button>
        <button onClick={() => { setTruth(hoped); setLooks(1); setSize(undefined); }}>A real effect, right size</button>
        <button onClick={() => { setTruth(hoped); setLooks(1); setSize(Math.round(suggested / 5)); }}>A real effect, too small a test</button>
      </div>
      {simulation.isError && <p className="state error">{simulation.error.message}</p>}
      {s && (
        <>
          <div className="kpi-grid" data-tour="result">
            <Kpi label="One of these experiments saw" value={`${points(s.example.difference)} points`}
              note={`95% range ${points(s.example.low)} to ${points(s.example.high)}, p = ${s.example.p_value.toFixed(3)}`} />
            <Kpi
              label={s.true_difference === 0 ? "False alarms, checking once" : "Found the effect (power)"}
              value={pct(s.significant_share)} tone={s.true_difference === 0 ? "warn" : s.significant_share >= 0.75 ? "good" : "bad"}
              note={`${num(RUNS)} experiments`} />
            {s.looks > 1 && (
              <Kpi label={`"Significant" at any of ${s.looks} checks`} value={pct(s.peeking_share)} tone="bad"
                note="what you get if you stop at the first good result" />
            )}
          </div>
          <SpecChart height={240} spec={{
            type: "chart", title: "What the experiments measured (difference in percentage points)", kind: "bar",
            x: "difference", series: ["not_significant", "significant"], band: null, stacked: true,
            data: s.histogram.map((b) => ({ difference: points(b.difference), not_significant: b.not_significant, significant: b.significant })),
          }} />
          <p className="muted small">
            The truth was {points(s.true_difference)} points. Experiments with the same truth still measure very different things.
          </p>
        </>
      )}
    </Card>
  );
}
