import { useState } from "react";

import * as s from "../../shared/lib/stats/index.ts";
import { Term } from "../../shared/ui/Term";
import { Lesson, Slider } from "./Parts";

const BASKETS = [8, 11, 12, 14, 15, 17, 18, 21, 23, 26, 29];

export function OutlierSimulator() {
  const [extra, setExtra] = useState(30);
  const all = [...BASKETS, extra];
  const max = 400;
  const x = (v: number) => 20 + (v / max) * 560;
  const mean = s.mean(all);
  const median = s.median(all);

  return (
    <>
      <div className="filters">
        <Slider label="Value of one more basket" value={extra} min={5} max={400} onChange={setExtra} show={`€${extra}`} />
      </div>
      <svg viewBox="0 0 600 100" className="interval-plot" role="img" aria-label={`Mean ${mean.toFixed(1)}, median ${median.toFixed(1)}`}>
        <line x1={20} x2={580} y1={60} y2={60} stroke="var(--muted-soft)" />
        {all.map((v, i) => <circle key={i} cx={x(v)} cy={60} r={5} fill={i === all.length - 1 ? "var(--seg-2)" : "var(--seg-1)"} fillOpacity={0.75} />)}
        <line x1={x(mean)} x2={x(mean)} y1={28} y2={60} stroke="var(--seg-2)" strokeWidth={2.5} />
        <text x={x(mean)} y={22} textAnchor="start">mean €{mean.toFixed(1)}</text>
        <line x1={x(median)} x2={x(median)} y1={60} y2={84} stroke="var(--seg-1)" strokeWidth={2.5} />
        <text x={x(median)} y={96} textAnchor="middle">median €{median.toFixed(1)}</text>
      </svg>
      <dl className="stats">
        <div><dt><Term id="mean">Mean</Term></dt><dd>€{mean.toFixed(2)}</dd></div>
        <div><dt><Term id="median">Median</Term></dt><dd>€{median.toFixed(2)}</dd></div>
        <div><dt><Term id="sd">Standard deviation</Term></dt><dd>€{s.sd(all).toFixed(2)}</dd></div>
      </dl>
      <Lesson
        see="One large basket drags the mean and inflates the spread. The median hardly moves."
        tryThis="Push the extra basket to €400 and count how many baskets are above the mean."
        matters="A few party or office orders can raise a store's “average basket” while the typical shopper spends the same as before."
      />
    </>
  );
}
