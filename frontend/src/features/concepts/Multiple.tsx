import { useMemo, useState } from "react";

import * as s from "../../shared/lib/stats/index.ts";
import { Term } from "../../shared/ui/Term";
import { Lesson, Slider } from "./Parts";

export function MultipleSimulator() {
  const [tests, setTests] = useState(40);
  const [strict, setStrict] = useState(false);
  const [seed, setSeed] = useState(3);
  // Every test compares two samples drawn from the same population: there is nothing to find.
  const values = useMemo(() => {
    const next = s.random(seed);
    return Array.from({ length: 100 }, () => {
      const a = Array.from({ length: 30 }, () => s.gaussian(next));
      const b = Array.from({ length: 30 }, () => s.gaussian(next));
      return s.welch(a, b).p;
    });
  }, [seed]);
  const shown = values.slice(0, tests);
  const bar = strict ? 0.05 / tests : 0.05;
  const alarms = shown.filter((p) => p < bar).length;

  return (
    <>
      <div className="filters">
        <Slider label="Things tested" value={tests} min={1} max={100} onChange={setTests} />
        <label className="check">
          <input type="checkbox" checked={strict} onChange={(e) => setStrict(e.target.checked)} />
          Bonferroni correction (0.05 ÷ number of tests)
        </label>
        <button onClick={() => setSeed(seed + 1)}>New data</button>
      </div>
      <div className="pgrid" aria-label={`${alarms} false alarms out of ${tests} tests`}>
        {shown.map((p, i) => <span key={i} className={p < bar ? "hit" : ""}>{p.toFixed(2)}</span>)}
      </div>
      <dl className="stats">
        <div><dt>“Significant” results, all false</dt><dd>{alarms}</dd></div>
        <div><dt>Chance of at least one, uncorrected</dt><dd>{((1 - 0.95 ** tests) * 100).toFixed(0)}%</dd></div>
        <div><dt><Term id="pvalue">p-value</Term> needed</dt><dd>below {bar.toPrecision(2)}</dd></div>
      </dl>
      <Lesson
        see="Every box is a test where nothing is going on, and some still come out “significant”."
        tryThis="Go from 1 test to 100, then switch on the correction."
        matters="Check 40 products for “sells better next to the entrance” and a couple will seem to, by luck alone. Re-test those before moving the shelves."
      />
    </>
  );
}
