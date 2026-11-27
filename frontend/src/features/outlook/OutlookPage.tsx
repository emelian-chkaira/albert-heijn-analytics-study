import { useState } from "react";

import { change, formatMeasure } from "../../shared/lib/measures";
import { DataTable } from "../../shared/ui/DataTable";
import { SpecChart } from "../../shared/ui/SpecChart";
import { Card, Kpi, Loaded, PageHeader, Select } from "../../shared/ui/ui";
import { type Forecast, type ForecastRequest, modelName, useBusinessForecast, useOptions } from "./api";

const HORIZONS: Record<string, number[]> = { day: [7, 14, 28], week: [4, 8, 13, 26], month: [3, 6, 12] };
const HISTORY: Record<string, number> = { day: 60, week: 104, month: 24 };

function Result({ data }: { data: Forecast }) {
  const rows = [
    ...data.history.slice(-HISTORY[data.grain]).map((h) => ({ period: h.period, actual: h.value })),
    ...data.forecast.map((f) => ({ period: f.period, forecast: f.value, low: f.low_80, high: f.high_80 })),
  ];
  return (
    <>
      <div className="kpi-grid">
        <Kpi label={`Expected ${data.label.toLowerCase()}`} value={formatMeasure(data.total, data.unit)} note={`next ${data.forecast.length} ${data.grain}s together`} />
        <Kpi label="Chosen model" value={modelName(data.model)} note={data.ensemble_members.map(modelName).join(", ") || `${data.backtest.folds} backtest rounds`} />
        <Kpi label="Backtest error (WAPE)" value={data.accuracy.wape_pct === null ? "–" : `${data.accuracy.wape_pct.toFixed(1)}%`} note="lower is better" />
        <Kpi
          label="Better than naive"
          value={change(data.skill_vs_naive_pct)}
          note="naive = repeat the last value"
          tone={data.skill_vs_naive_pct && data.skill_vs_naive_pct > 0 ? "good" : "warn"}
        />
      </div>
      <Card title="History and forecast" hint="The shaded band is the 80% range, sized from the errors in past tests.">
        <SpecChart
          height={320}
          spec={{ type: "chart", title: "forecast", kind: "line", x: "period", series: ["actual", "forecast"], band: ["low", "high"], data: rows as never }}
        />
      </Card>
      <div className="grid-2">
        <Card title="Forecast values">
          <DataTable columns={["period", "value", "low_80", "high_80", "low_95", "high_95"]} rows={data.forecast} />
        </Card>
        <Card title="Model leaderboard" hint="Every model forecast the past using only earlier data. MASE below 1 beats repeating last season.">
          <DataTable columns={["model", "mase", "wape_pct", "mae", "rmse"]} rows={data.leaderboard.map((s) => ({ ...s, model: modelName(s.model) }))} />
        </Card>
      </div>
      <Card title="Things to keep in mind">
        <ul className="insights">
          {data.notes.map((n) => <li key={n}>{n}</li>)}
          {data.anomalies.length > 0 && <li>Unusual periods in the past: {data.anomalies.map((a) => a.period).join(", ")}</li>}
        </ul>
      </Card>
    </>
  );
}

export default function OutlookPage() {
  const options = useOptions();
  const [params, setParams] = useState<ForecastRequest>({ metric: "revenue", grain: "week", horizon: 8, category: "", branch: "" });
  const set = (patch: Partial<ForecastRequest>) => setParams((p) => ({ ...p, ...patch }));
  const forecast = useBusinessForecast(params);

  return (
    <>
      <PageHeader title="Business outlook">
        Future sales for the whole business, a category or a branch. Eight forecasting methods compete; the one that did best on the past wins.
      </PageHeader>
      <div className="filters">
        <Select label="Measure" value={params.metric} onChange={(v) => set({ metric: v })}>
          {options.data?.metrics.filter((m) => m.additive).map((m) => <option key={m.key} value={m.key}>{m.label}</option>)}
        </Select>
        <Select label="Per" value={params.grain} onChange={(v) => set({ grain: v, horizon: HORIZONS[v][1] })}>
          <option value="day">day</option>
          <option value="week">week</option>
          <option value="month">month</option>
        </Select>
        <Select label="Steps ahead" value={params.horizon} onChange={(v) => set({ horizon: Number(v) })}>
          {HORIZONS[params.grain].map((h) => <option key={h} value={h}>{h}</option>)}
        </Select>
        <Select label="Category" value={params.category} onChange={(v) => set({ category: v })}>
          <option value="">All categories</option>
          {options.data?.categories.map((c) => <option key={c}>{c}</option>)}
        </Select>
        <Select label="Branch" value={params.branch} onChange={(v) => set({ branch: v })}>
          <option value="">All branches</option>
          {options.data?.branches.map((b) => <option key={b}>{b}</option>)}
        </Select>
      </div>
      {forecast.isFetching && <p className="state">Testing the models… daily forecasts take about ten seconds.</p>}
      <Loaded query={forecast}>{(data) => <Result data={data} />}</Loaded>
    </>
  );
}
