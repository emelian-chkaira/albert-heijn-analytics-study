import {
  Bar, BarChart, CartesianGrid, ComposedChart, ErrorBar, Line, ReferenceLine, ResponsiveContainer,
  Scatter, ScatterChart, Tooltip, XAxis, YAxis,
} from "recharts";

import { short } from "../../../shared/lib/measures";
import { type Chart, fmt } from "../domain/findings.ts";

const axis = { type: "number" as const, domain: ["auto", "auto"] as [string, string], tickFormatter: short };

export function ScatterPlot({ x, y, points, line, zero }: {
  x: string; y: string; points: { x: number; y: number }[]; line?: [number, number][]; zero?: boolean;
}) {
  return (
    <ResponsiveContainer width="100%" height={300}>
      <ScatterChart margin={{ top: 8, right: 16, bottom: 22, left: 8 }}>
        <CartesianGrid />
        <XAxis {...axis} dataKey="x" name={x} label={{ value: x, position: "insideBottom", offset: -14 }} />
        <YAxis {...axis} dataKey="y" name={y} width={64} label={{ value: y, angle: -90, position: "insideLeft" }} />
        <Tooltip formatter={(v: number) => fmt(v, 4)} cursor={{ stroke: "var(--muted-soft)" }} />
        {zero && <ReferenceLine y={0} stroke="var(--muted)" />}
        <Scatter isAnimationActive={false} data={points} fill="var(--seg-1)" fillOpacity={0.55} />
        {line && (
          <ReferenceLine segment={line.map(([a, b]) => ({ x: a, y: b }))} stroke="var(--seg-2)" strokeWidth={2.5} />
        )}
      </ScatterChart>
    </ResponsiveContainer>
  );
}

export function FindingChart({ chart }: { chart: Chart }) {
  if (chart.kind === "scatter") {
    return (
      <>
        <ScatterPlot x={chart.x} y={chart.y} points={chart.points} line={chart.line} />
        <p className="hint">Each dot is a row. The line is the best straight fit.</p>
      </>
    );
  }
  if (chart.kind === "groups") {
    const data = chart.groups.map((g) => ({ ...g, spread: [g.mean - g.low, g.high - g.mean] }));
    return (
      <>
        <ResponsiveContainer width="100%" height={280}>
          <BarChart data={data} margin={{ top: 8, right: 12, bottom: 0, left: 8 }}>
            <CartesianGrid vertical={false} />
            <XAxis dataKey="group" interval={0} tickFormatter={(v: string) => (v.length > 14 ? `${v.slice(0, 13)}…` : v)} />
            <YAxis tickFormatter={short} width={56} />
            <Tooltip formatter={(v: number) => [fmt(v, 4), `Average ${chart.y}`]} cursor={{ fill: "var(--surface-2)" }} />
            <Bar isAnimationActive={false} dataKey="mean" fill="var(--seg-1)" radius={[4, 4, 0, 0]} maxBarSize={48}>
              <ErrorBar dataKey="spread" stroke="var(--ink)" width={8} strokeWidth={1.5} />
            </Bar>
          </BarChart>
        </ResponsiveContainer>
        <p className="hint">Bar: average {chart.y}. Whisker: 95% confidence interval of that average. Rows per group: {chart.groups.map((g) => `${g.group} ${g.n}`).join(", ")}.</p>
      </>
    );
  }
  return (
    <>
      <ul className="legend plain">
        {chart.categories.map((c, i) => <li key={c}><i style={{ background: `var(--seg-${(i % 8) + 1})` }} />{c}</li>)}
      </ul>
      <div className="shares">
        {chart.rows.map((row) => (
          <div key={row.group}>
            <span>{row.group} <small className="muted">({row.n})</small></span>
            <div>
              {row.shares.map((share, i) => (
                <i key={chart.categories[i]} style={{ width: `${share * 100}%`, background: `var(--seg-${(i % 8) + 1})` }}
                  title={`${chart.categories[i]}: ${(share * 100).toFixed(0)}%`}>
                  {share >= 0.1 && <b>{(share * 100).toFixed(0)}%</b>}
                </i>
              ))}
            </div>
          </div>
        ))}
      </div>
      <p className="hint">Each bar is 100% of one group. If the two columns were unrelated, all bars would look alike.</p>
    </>
  );
}

export function SeriesChart({ series }: { series: { date: string; value: number; smooth: number | null; trend: number }[] }) {
  return (
    <ResponsiveContainer width="100%" height={300}>
      <ComposedChart data={series} margin={{ top: 8, right: 12, bottom: 0, left: 8 }}>
        <CartesianGrid vertical={false} />
        <XAxis dataKey="date" minTickGap={40} />
        <YAxis tickFormatter={short} width={56} domain={["auto", "auto"]} />
        <Tooltip formatter={(v: number, name: string) => [fmt(v, 4), name]} />
        <Line isAnimationActive={false} dataKey="value" name="Value" stroke="var(--seg-1)" strokeOpacity={0.45} dot={false} />
        <Line isAnimationActive={false} dataKey="smooth" name="Moving average" stroke="var(--seg-1)" strokeWidth={2.5} dot={false} />
        <Line isAnimationActive={false} dataKey="trend" name="Straight trend" stroke="var(--seg-2)" strokeWidth={2} dot={false} />
      </ComposedChart>
    </ResponsiveContainer>
  );
}

export function Histogram({ data }: { data: { label: string; count: number }[] }) {
  return (
    <ResponsiveContainer width="100%" height={110}>
      <BarChart data={data} margin={{ top: 4, right: 0, bottom: 0, left: 0 }} barCategoryGap={2}>
        <XAxis dataKey="label" hide />
        <Tooltip formatter={(v: number) => [v, "rows"]} cursor={{ fill: "var(--surface-2)" }} />
        <Bar isAnimationActive={false} dataKey="count" fill="var(--seg-1)" radius={[3, 3, 0, 0]} />
      </BarChart>
    </ResponsiveContainer>
  );
}
