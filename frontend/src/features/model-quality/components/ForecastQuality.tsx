import { Bar, BarChart, CartesianGrid, LabelList, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";

import { longDate, MODEL_LABEL, num, pct, signedPct } from "../../../shared/lib/format";
import { Card, Kpi } from "../../../shared/ui/ui";
import type { ForecastQuality as Quality } from "../api";

const FEATURE_LABEL: Record<string, string> = {
  promo_target: "Promotion planned in target week",
  roll_mean_8: "Average of last 8 weeks",
  roll_mean_4: "Average of last 4 weeks",
  roll_mean_13: "Average of last 13 weeks",
  roll_std_8: "Variability of last 8 weeks",
  units_last_year: "Same week last year",
  product_id: "Product",
  store_id: "Store",
  category_code: "Category",
  base_price: "Shelf price",
  horizon: "Weeks ahead",
  lag_0: "Sales in latest week",
  lag_1: "Sales 1 week earlier",
  lag_2: "Sales 2 weeks earlier",
  lag_3: "Sales 3 weeks earlier",
  promo_now: "Promotion in latest week",
  woy_sin: "Time of year (sin)",
  woy_cos: "Time of year (cos)",
  holiday_target: "Holiday week",
};

export function ForecastQuality({ metrics: rows, report }: Quality) {
  const overall = rows.filter((r) => r.horizon === 0).sort((a, b) => a.wape - b.wape);
  const model = overall.find((r) => r.model === "model")!;
  const bestBaseline = overall.find((r) => r.model !== "model")!;
  const byHorizon = [1, 2, 3, 4].map((h) => ({
    horizon: `${h} wk ahead`,
    model: rows.find((r) => r.model === "model" && r.horizon === h)?.wape ?? 0,
    naive: rows.find((r) => r.model === "naive_last_week" && r.horizon === h)?.wape ?? 0,
  }));
  const importance = report.feature_importance.slice(0, 8).map((f) => ({
    ...f, label: FEATURE_LABEL[f.feature] ?? f.feature,
  }));

  return (
    <>
      <h2 className="section">Demand forecast</h2>
      <div className="kpi-grid">
        <Kpi label="Model error (WAPE)" value={pct(model.wape, 1)} note="share of volume forecast wrongly" />
        <Kpi label="Best simple baseline" value={pct(bestBaseline.wape, 1)} note={MODEL_LABEL[bestBaseline.model]} />
        <Kpi label="Error removed" value={pct(1 - model.wape / bestBaseline.wape)} note="model vs best baseline" tone="good" />
        <Kpi
          label="Range coverage"
          value={pct(report.interval_coverage, 1)}
          note={`target ${pct(report.interval_target)}: the range is slightly too narrow`}
          tone="warn"
        />
        <Kpi label="Bias" value={signedPct(model.bias)} note="positive = forecasts too high" />
      </div>
      <p className="hint">
        Backtest: trained on {num(report.train_rows)} rows, tested on {num(report.test_rows)} rows
        from {longDate(report.test_start)} to {longDate(report.test_end)} (the last 12 weeks).
      </p>

      <div className="grid-2">
        <Card title="Error by method" hint="Lower is better. All horizons together.">
          <div className="table-wrap">
            <table>
              <thead>
                <tr><th>Method</th><th className="right">WAPE</th><th className="right">MAE (units)</th><th className="right">Bias</th></tr>
              </thead>
              <tbody>
                {overall.map((r) => (
                  <tr key={r.model} className={r.model === "model" ? "selected" : ""}>
                    <td>{MODEL_LABEL[r.model] ?? r.model}</td>
                    <td className="right">{pct(r.wape, 1)}</td>
                    <td className="right">{r.mae.toFixed(1)}</td>
                    <td className="right">{signedPct(r.bias)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>
        <Card title="Error by horizon" hint="Forecasts further ahead are harder. Model (green) vs naive (grey).">
          <ResponsiveContainer width="100%" height={220}>
            <BarChart data={byHorizon} margin={{ top: 16, right: 8, bottom: 0, left: 0 }}>
              <CartesianGrid vertical={false} stroke="var(--line)" />
              <XAxis dataKey="horizon" />
              <YAxis width={40} tickFormatter={(v: number) => pct(v)} />
              <Tooltip formatter={(v: number, name: string) => [pct(v, 1), name === "model" ? "Model" : "Naive"]} />
              <Bar dataKey="model" fill="var(--accent)" radius={[2, 2, 0, 0]} />
              <Bar dataKey="naive" fill="var(--muted-soft)" radius={[2, 2, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </Card>
      </div>

      <Card
        title="What the forecast relies on"
        hint="Permutation importance: how much the error grows when one input is shuffled. Longer bar = the model depends on it more."
      >
        <ResponsiveContainer width="100%" height={280}>
          <BarChart data={importance} layout="vertical" margin={{ top: 0, right: 48, bottom: 0, left: 8 }}>
            <XAxis type="number" hide />
            <YAxis type="category" dataKey="label" width={230} tickLine={false} axisLine={false} />
            <Bar dataKey="importance" fill="var(--accent)" radius={[0, 2, 2, 0]} isAnimationActive={false}>
              <LabelList dataKey="importance" position="right" formatter={(v: number) => v.toFixed(2)} />
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      </Card>
    </>
  );
}
