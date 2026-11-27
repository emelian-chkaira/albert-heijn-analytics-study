import { type FormEvent, useState } from "react";
import { Line, LineChart, ReferenceLine, ResponsiveContainer, Tooltip, YAxis } from "recharts";

import { change, formatMeasure } from "../../shared/lib/measures";
import { Badge, Card, Loaded, PageHeader, Select } from "../../shared/ui/ui";
import { useOptions } from "../outlook/api";
import { type Kpi, useAddKpi, useDeleteKpi, useKpis } from "./api";

const STATUS = {
  on_track: ["good", "On track"], at_risk: ["warn", "At risk"],
  off_track: ["bad", "Off track"], no_data: ["info", "No data"],
} as const;

function KpiCard({ kpi, onDelete }: { kpi: Kpi; onDelete: () => void }) {
  const [tone, text] = STATUS[kpi.status];
  const scope = [kpi.category, kpi.branch].filter(Boolean).join(" · ");
  return (
    <section className="card">
      <header className="row-between">
        <h2>{kpi.name}</h2>
        <Badge tone={tone}>{text}</Badge>
      </header>
      {scope && <p className="hint">{scope}</p>}
      <div className="price">
        <strong>{formatMeasure(kpi.actual, kpi.unit)}</strong>
        <span className="muted">in {kpi.month}</span>
      </div>
      <p className="hint">
        Target {kpi.direction === "up" ? "at least" : "at most"} {formatMeasure(kpi.target, kpi.unit)}
        <br />
        {change(kpi.vs_previous_month_pct)} on last month · {change(kpi.vs_last_year_pct)} on last year
      </p>
      <ResponsiveContainer width="100%" height={70}>
        <LineChart data={kpi.trend}>
          <YAxis hide domain={[(min: number) => Math.min(min, kpi.target), (max: number) => Math.max(max, kpi.target)]} />
          <ReferenceLine y={kpi.target} stroke="var(--muted)" strokeDasharray="4 4" />
          <Tooltip
            formatter={(v: number) => [formatMeasure(v, kpi.unit), kpi.label]}
            labelFormatter={(_, p) => p[0]?.payload.month ?? ""}
            contentStyle={{ background: "var(--surface)", border: "1px solid var(--line)", borderRadius: 10 }}
          />
          <Line isAnimationActive={false} dataKey="value" stroke="var(--accent)" strokeWidth={2} dot={false} />
        </LineChart>
      </ResponsiveContainer>
      <button className="link" onClick={onDelete}>Remove</button>
    </section>
  );
}

function NewKpiForm() {
  const options = useOptions();
  const add = useAddKpi();
  const [name, setName] = useState("");
  const [metric, setMetric] = useState("revenue");
  const [target, setTarget] = useState("");
  const [direction, setDirection] = useState("up");
  const [category, setCategory] = useState("");
  const [branch, setBranch] = useState("");

  const submit = (event: FormEvent) => {
    event.preventDefault();
    add.mutate(
      { name, metric, target: Number(target), direction, category: category || null, branch: branch || null },
      { onSuccess: () => { setName(""); setTarget(""); } },
    );
  };

  return (
    <Card title="Add a KPI" hint="Values are monthly and use complete months only.">
      <form className="filters" onSubmit={submit}>
        <label className="field grow"><span>Name</span><input type="text" value={name} maxLength={80} required onChange={(e) => setName(e.target.value)} /></label>
        <Select label="Measure" value={metric} onChange={setMetric}>
          {options.data?.metrics.map((m) => <option key={m.key} value={m.key}>{m.label}</option>)}
        </Select>
        <Select label="Better when" value={direction} onChange={setDirection}>
          <option value="up">higher</option>
          <option value="down">lower</option>
        </Select>
        <label className="field"><span>Monthly target</span><input type="text" inputMode="decimal" value={target} required pattern="-?[0-9]+([.][0-9]+)?" onChange={(e) => setTarget(e.target.value)} /></label>
        <Select label="Category" value={category} onChange={setCategory}>
          <option value="">All</option>
          {options.data?.categories.map((c) => <option key={c}>{c}</option>)}
        </Select>
        <Select label="Branch" value={branch} onChange={setBranch}>
          <option value="">All</option>
          {options.data?.branches.map((b) => <option key={b}>{b}</option>)}
        </Select>
        <button type="submit" disabled={add.isPending}>Add KPI</button>
      </form>
      {add.error && <p className="state error">{add.error.message}</p>}
    </Card>
  );
}

export default function KpisPage() {
  const kpis = useKpis();
  const del = useDeleteKpi();
  return (
    <>
      <PageHeader title="KPIs and targets">
        The measures to watch, each against a target. The starting targets are last year's monthly average, 3% better: edit them to your own.
      </PageHeader>
      <Loaded query={kpis}>
        {(items) => (
          <div className="segment-grid">
            {items.map((k) => <KpiCard key={k.id} kpi={k} onDelete={() => del.mutate(k.id)} />)}
          </div>
        )}
      </Loaded>
      <NewKpiForm />
    </>
  );
}
