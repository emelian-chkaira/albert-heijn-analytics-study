import { useMemo, useState } from "react";
import { Bar, BarChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";

import * as s from "../../shared/lib/stats/index.ts";
import { Term } from "../../shared/ui/Term";
import { Lesson, Slider } from "./Parts";

/** Basket values in euros: many small ones, a few very large ones. */
const POPULATION = (() => {
  const next = s.random(11);
  return Array.from({ length: 20000 }, () => Math.exp(s.gaussian(next, 2.7, 0.8)));
})();
const MEAN = s.mean(POPULATION);
const SPREAD = s.sd(POPULATION);

const bins = (values: number[], range: [number, number]) =>
  s.histogram(values, 36, range).map((b) => ({ at: b.from.toFixed(1), count: b.count }));

function Chart({ data, colour }: { data: { at: string; count: number }[]; colour: string }) {
  return (
    <ResponsiveContainer width="100%" height={220}>
      <BarChart data={data} barCategoryGap={1}>
        <XAxis dataKey="at" tickFormatter={(v: string) => `€${Math.round(Number(v))}`} interval={5} />
        <YAxis hide />
        <Tooltip formatter={(v: number) => [v, "count"]} labelFormatter={(v: string) => `from €${v}`} cursor={{ fill: "var(--surface-2)" }} />
        <Bar isAnimationActive={false} dataKey="count" fill={colour} radius={[2, 2, 0, 0]} />
      </BarChart>
    </ResponsiveContainer>
  );
}

export function SamplingSimulator() {
  const [size, setSize] = useState(5);
  const [seed, setSeed] = useState(1);
  const means = useMemo(() => {
    const next = s.random(seed * 101 + size);
    return Array.from({ length: 2000 }, () => {
      let total = 0;
      for (let i = 0; i < size; i++) total += POPULATION[Math.floor(next() * POPULATION.length)];
      return total / size;
    });
  }, [size, seed]);

  return (
    <>
      <div className="filters">
        <Slider label="Baskets in each sample" value={size} min={1} max={200} onChange={setSize} />
        <button onClick={() => setSeed(seed + 1)}>New samples</button>
      </div>
      <div className="grid-2">
        <section><h3>Single baskets (the population)</h3><Chart data={bins(POPULATION, [0, 80])} colour="var(--seg-1)" /></section>
        <section><h3>Averages of 2,000 samples</h3><Chart data={bins(means, [0, 36])} colour="var(--seg-2)" /></section>
      </div>
      <dl className="stats">
        <div><dt>True average basket</dt><dd>€{MEAN.toFixed(2)}</dd></div>
        <div><dt>Spread of sample averages</dt><dd>€{s.sd(means).toFixed(2)}</dd></div>
        <div><dt>Theory: spread ÷ √size</dt><dd>€{(SPREAD / Math.sqrt(size)).toFixed(2)}</dd></div>
        <div><dt><Term id="skew">Skewness</Term> of averages</dt><dd>{s.skewness(means).toFixed(2)}</dd></div>
      </dl>
      <Lesson
        see="Single baskets are lopsided. Their averages become narrower and more bell-shaped as the sample grows: the central limit theorem, the reason so many tests work on data that is not normal."
        tryThis="Move from 1 to 25 baskets, then to 100. Four times the sample only halves the spread."
        matters="An average basket value from one quiet morning in one store can be far off. The same average from a week is steady enough to act on."
      />
    </>
  );
}
