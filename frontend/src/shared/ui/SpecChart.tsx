// Draws the chart descriptions the API returns (bar, line, scatter, optionally with a band).
import {
  Area, Bar, CartesianGrid, ComposedChart, Legend, Line, ReferenceLine, ResponsiveContainer,
  Scatter, Tooltip, XAxis, YAxis,
} from "recharts";

import { short } from "../lib/measures";

export interface ChartSpec {
  type: "chart";
  title: string;
  kind: "bar" | "line" | "scatter";
  x: string;
  series: string[];
  band: [string, string] | null;
  stacked?: boolean;   // bars on top of each other: parts of one total
  data: Record<string, string | number | null>[];
}

const colour = (i: number) => `var(--seg-${(i % 8) + 1})`;
const label = (v: unknown) => (typeof v === "string" ? v.replace(/T00:00:00.*$/, "") : String(v));

export function SpecChart({ spec, height = 280 }: { spec: ChartSpec; height?: number }) {
  const rows = spec.band
    ? spec.data.map((r) => {
        const [low, high] = spec.band!.map((k) => r[k]);
        return { ...r, _band: low === null || low === undefined ? null : [low, high] };
      })
    : spec.data;
  const numericX = spec.kind === "scatter";
  // Long category names need slanted labels.
  const slant = spec.kind === "bar" && spec.data.some((r) => label(r[spec.x]).length > 8) && spec.data.length > 4;

  return (
    <ResponsiveContainer width="100%" height={height + (slant ? 60 : 0)}>
      <ComposedChart data={rows} margin={{ top: 8, right: 12, bottom: 0, left: 4 }}>
        <CartesianGrid stroke="var(--line)" vertical={false} />
        <XAxis
          dataKey={spec.x}
          type={numericX ? "number" : "category"}
          domain={numericX ? ["auto", "auto"] : undefined}
          tickFormatter={numericX ? short : label}
          angle={slant ? -35 : 0}
          textAnchor={slant ? "end" : "middle"}
          height={slant ? 90 : 30}
          interval={slant ? 0 : "preserveStartEnd"}
          minTickGap={16}
        />
        <YAxis tickFormatter={short} width={56} domain={["auto", "auto"]} />
        {/* Bars must start at zero, also when every value is negative. */}
        {spec.kind === "bar" && <ReferenceLine y={0} ifOverflow="extendDomain" stroke="var(--muted-soft)" />}
        <Tooltip
          formatter={(v: unknown, name: string) =>
            Array.isArray(v) ? [`${short(Number(v[0]))} – ${short(Number(v[1]))}`, "80% range"] : [short(Number(v)), name]
          }
          labelFormatter={label}
          contentStyle={{ background: "var(--surface)", border: "1px solid var(--line)", borderRadius: 10 }}
        />
        {spec.series.length > 1 && <Legend />}
        {spec.band && <Area isAnimationActive={false} dataKey="_band" name="80% range" stroke="none" fill="var(--accent)" fillOpacity={0.18} />}
        {spec.series.map((key, i) => {
          const name = key.replaceAll("_", " ");
          if (spec.kind === "bar") {
            return <Bar isAnimationActive={false} key={key} dataKey={key} name={name} fill={colour(i)} radius={spec.stacked ? 0 : [3, 3, 0, 0]} stackId={spec.stacked ? "all" : undefined} />;
          }
          if (spec.kind === "scatter") return <Scatter isAnimationActive={false} key={key} dataKey={key} name={name} fill={colour(i)} fillOpacity={0.5} />;
          return <Line isAnimationActive={false} key={key} dataKey={key} name={name} stroke={colour(i)} dot={false} strokeWidth={2} />;
        })}
      </ComposedChart>
    </ResponsiveContainer>
  );
}
