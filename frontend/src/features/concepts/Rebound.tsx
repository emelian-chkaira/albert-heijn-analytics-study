import { useMemo, useState } from "react";
import { CartesianGrid, ReferenceLine, ResponsiveContainer, Scatter, ScatterChart, Tooltip, XAxis, YAxis } from "recharts";

import * as s from "../../shared/lib/stats/index.ts";
import { Lesson, Slider } from "./Parts";

export function ReboundSimulator() {
  const [noise, setNoise] = useState(8);
  const [seed, setSeed] = useState(5);
  const branches = useMemo(() => {
    const next = s.random(seed);
    return Array.from({ length: 60 }, () => {
      const true_ = s.gaussian(next, 100, 6);   // each branch's real level, unchanged all along
      return { first: true_ + s.gaussian(next, 0, noise), second: true_ + s.gaussian(next, 0, noise) };
    }).sort((a, b) => a.first - b.first);
  }, [noise, seed]);
  const worst = branches.slice(0, 10);
  const best = branches.slice(-10);
  const average = (list: typeof branches, key: "first" | "second") => s.mean(list.map((b) => b[key]));
  const axis = { type: "number" as const, domain: [60, 140] as [number, number], allowDataOverflow: true };

  return (
    <>
      <div className="filters">
        <Slider label="Random noise per month" value={noise} min={0} max={20} onChange={setNoise} />
        <button onClick={() => setSeed(seed + 1)}>New months</button>
      </div>
      <ResponsiveContainer width="100%" height={300}>
        <ScatterChart margin={{ top: 8, right: 16, bottom: 20, left: 8 }}>
          <CartesianGrid />
          <XAxis {...axis} dataKey="first" name="Month 1" label={{ value: "Month 1 sales index", position: "insideBottom", offset: -12 }} />
          <YAxis {...axis} dataKey="second" name="Month 2" width={56} label={{ value: "Month 2", angle: -90, position: "insideLeft" }} />
          <ReferenceLine segment={[{ x: 60, y: 60 }, { x: 140, y: 140 }]} stroke="var(--muted)" />
          <Tooltip formatter={(v: number) => v.toFixed(1)} />
          <Scatter isAnimationActive={false} data={branches.slice(10, -10)} fill="var(--muted-soft)" name="Others" />
          <Scatter isAnimationActive={false} data={worst} fill="var(--seg-2)" name="10 worst in month 1" />
          <Scatter isAnimationActive={false} data={best} fill="var(--seg-1)" name="10 best in month 1" />
        </ScatterChart>
      </ResponsiveContainer>
      <ul className="legend plain">
        <li><i style={{ background: "var(--seg-2)" }} />10 worst in month 1</li>
        <li><i style={{ background: "var(--seg-1)" }} />10 best in month 1</li>
        <li><i style={{ background: "var(--muted-soft)" }} />the other 40</li>
      </ul>
      <dl className="stats">
        <div><dt>Worst 10: month 1 → 2</dt><dd>{average(worst, "first").toFixed(1)} → {average(worst, "second").toFixed(1)}</dd></div>
        <div><dt>Best 10: month 1 → 2</dt><dd>{average(best, "first").toFixed(1)} → {average(best, "second").toFixed(1)}</dd></div>
        <div><dt>What was done to them</dt><dd>nothing</dd></div>
      </dl>
      <Lesson
        see="The worst branches improve and the best slip, though no branch changed at all. Part of an extreme result was luck, and luck does not repeat."
        tryThis="Set noise to 0: the effect disappears. Turn it up: the “improvement” grows."
        matters="Send a coach to the 10 weakest stores and they will probably improve either way. Only comparing with similar stores that got no coach shows what the coach added."
      />
    </>
  );
}
