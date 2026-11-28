import { useMemo, useState } from "react";

import * as s from "../../shared/lib/stats/index.ts";
import { Lesson, Slider } from "./Parts";

const TRUE = 20;
const SPREAD = 8;
const RUNS = 60;

export function IntervalSimulator() {
  const [size, setSize] = useState(25);
  const [level, setLevel] = useState(95);
  const [seed, setSeed] = useState(1);
  const intervals = useMemo(() => {
    const next = s.random(seed);
    return Array.from({ length: RUNS }, () => {
      const sample = Array.from({ length: size }, () => s.gaussian(next, TRUE, SPREAD));
      const [low, high] = s.meanInterval(sample, level / 100);
      return { low, high, mean: s.mean(sample), hit: low <= TRUE && TRUE <= high };
    });
  }, [size, level, seed]);
  const missed = intervals.filter((i) => !i.hit).length;
  const x = (v: number) => ((Math.min(Math.max(v, 10), 30) - 10) / 20) * 600;

  return (
    <>
      <div className="filters">
        <Slider label="Observations per study" value={size} min={5} max={200} onChange={setSize} />
        <Slider label="Confidence level" value={level} min={50} max={99} onChange={setLevel} show={`${level}%`} />
        <button onClick={() => setSeed(seed + 1)}>Run 60 new studies</button>
      </div>
      <svg viewBox={`0 0 600 ${RUNS * 6 + 20}`} className="interval-plot" role="img" aria-label={`${RUNS} intervals, ${missed} miss the true value`}>
        <line x1={x(TRUE)} x2={x(TRUE)} y1={0} y2={RUNS * 6} stroke="var(--ink)" strokeWidth={1.5} />
        {intervals.map((i, n) => (
          <g key={n} stroke={i.hit ? "var(--seg-1)" : "var(--bad)"}>
            <line x1={x(i.low)} x2={x(i.high)} y1={n * 6 + 3} y2={n * 6 + 3} strokeWidth={i.hit ? 2 : 3} />
            <circle cx={x(i.mean)} cy={n * 6 + 3} r={i.hit ? 1.6 : 2.6} fill="var(--surface)" />
          </g>
        ))}
        <text x={x(TRUE)} y={RUNS * 6 + 15} textAnchor="middle">true value 20</text>
      </svg>
      <dl className="stats">
        <div><dt>Intervals that miss the truth (red)</dt><dd>{missed} of {RUNS}</dd></div>
        <div><dt>Expected misses</dt><dd>about {((1 - level / 100) * RUNS).toFixed(0)}</dd></div>
        <div><dt>Typical width</dt><dd>{s.mean(intervals.map((i) => i.high - i.low)).toFixed(1)}</dd></div>
      </dl>
      <Lesson
        see="Each line is one study of the same truth. Most cover it, some do not, and a study cannot know which kind it is."
        tryThis="Raise the confidence level: fewer misses, wider lines. Raise the sample size: narrower lines, same share of misses."
        matters="“The new layout lifts sales by 4%” means little without the range. From −1% to +9% and from +3.5% to +4.5% call for different decisions."
      />
    </>
  );
}
