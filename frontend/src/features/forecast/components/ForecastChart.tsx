import { useMemo } from "react";
import {
  Area, CartesianGrid, ComposedChart, Legend, Line, ReferenceLine, ResponsiveContainer, Tooltip,
  XAxis, YAxis,
} from "recharts";

import { longDate, num, shortDate } from "../../../shared/lib/format";
import type { Series, WhatIf } from "../api";

interface Row {
  week: string;
  units?: number;
  forecast?: number;
  band?: [number, number];
  scenario?: number;
}

/** Join history, forecast and an optional what-if scenario into one row per week. */
function toRows(series: Series, scenario?: WhatIf): Row[] {
  const rows: Row[] = series.history.map((h) => ({ week: h.week_start, units: h.units }));
  // Start the forecast line at the last real value so the two lines connect.
  const last = rows[rows.length - 1];
  if (last) last.forecast = last.units;
  const scenarioByWeek = new Map(scenario?.points.map((p) => [p.week_start, p.scenario]));
  if (last && scenarioByWeek.size) last.scenario = last.units;
  for (const f of series.forecast) {
    rows.push({
      week: f.week_start,
      forecast: Math.round(f.p50),
      band: [Math.round(f.p10), Math.round(f.p90)],
      scenario: scenarioByWeek.has(f.week_start) ? Math.round(scenarioByWeek.get(f.week_start)!) : undefined,
    });
  }
  return rows;
}

export function ForecastChart({ series, scenario, scenarioLabel }: {
  series: Series; scenario?: WhatIf; scenarioLabel?: string;
}) {
  const rows = useMemo(() => toRows(series, scenario), [series, scenario]);
  const lastWeek = series.history[series.history.length - 1]?.week_start;

  return (
    <ResponsiveContainer width="100%" height={340}>
      <ComposedChart data={rows} margin={{ top: 8, right: 16, bottom: 0, left: 8 }}>
        <CartesianGrid vertical={false} stroke="var(--line)" />
        <XAxis dataKey="week" tickFormatter={shortDate} minTickGap={40} />
        <YAxis width={56} tickFormatter={(v: number) => num(v)} />
        <Tooltip
          labelFormatter={(l: string) => `Week of ${longDate(l)}`}
          formatter={(value: number | [number, number], name: string) =>
            Array.isArray(value) ? [`${num(value[0])} to ${num(value[1])}`, name] : [num(value), name]
          }
        />
        <Legend />
        {lastWeek && <ReferenceLine x={lastWeek} stroke="var(--muted)" strokeDasharray="3 3" />}
        <Area dataKey="band" name="80% range" stroke="none" fill="var(--accent-soft)" legendType="square" />
        <Line dataKey="units" name="Units sold" stroke="var(--ink)" strokeWidth={2} dot={false} />
        <Line dataKey="forecast" name="Forecast" stroke="var(--accent)" strokeWidth={2.5} dot={{ r: 3 }} />
        {scenario && (
          <Line dataKey="scenario" name={scenarioLabel} stroke="var(--warn)" strokeWidth={2.5} strokeDasharray="6 4" dot={{ r: 3 }} />
        )}
      </ComposedChart>
    </ResponsiveContainer>
  );
}
