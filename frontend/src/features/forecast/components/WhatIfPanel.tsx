import { eur, num, signedPct } from "../../../shared/lib/format";
import { Card } from "../../../shared/ui/ui";
import type { WhatIf } from "../api";

export function WhatIfPanel({ enabled, discount, onDiscount, onRun, running, error, result }: {
  enabled: boolean;
  discount: number;
  onDiscount: (percent: number) => void;
  onRun: () => void;
  running: boolean;
  error?: string;
  result?: WhatIf;
}) {
  return (
    <Card title="What if we run a promotion?" hint="Re-runs the model with a discount planned for all four weeks.">
      {enabled ? (
        <div className="whatif">
          <label className="field grow" htmlFor="whatif-discount">
            <span>Discount: {discount}%</span>
            <input
              id="whatif-discount" type="range" min={0} max={40} step={5} value={discount}
              onChange={(e) => onDiscount(Number(e.target.value))}
            />
          </label>
          <button type="button" disabled={running} onClick={onRun}>
            {running ? "Running…" : "Run scenario"}
          </button>
          {error && <p className="state error">{error}</p>}
          {result && (
            <dl className="stats">
              <div><dt>Units without promotion</dt><dd>{num(result.baseline_units)}</dd></div>
              <div><dt>Units with promotion</dt><dd>{num(result.scenario_units)}</dd></div>
              <div><dt>Volume change</dt><dd>{signedPct(result.uplift)}</dd></div>
              <div>
                <dt>Revenue change</dt>
                <dd>
                  {signedPct(result.scenario_revenue / result.baseline_revenue - 1)}{" "}
                  ({eur(result.scenario_revenue - result.baseline_revenue)})
                </dd>
              </div>
            </dl>
          )}
        </div>
      ) : (
        <p className="state">Choose one store and one product above to test a promotion.</p>
      )}
    </Card>
  );
}
