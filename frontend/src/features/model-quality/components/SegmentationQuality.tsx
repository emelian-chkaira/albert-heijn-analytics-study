import { Bar, BarChart, CartesianGrid, Cell, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";

import { Card } from "../../../shared/ui/ui";
import type { SegmentationReport } from "../api";

export function SegmentationQuality({ report }: { report: SegmentationReport }) {
  const silhouette = Object.entries(report.silhouette_by_k).map(([k, score]) => ({
    k: `k = ${k}`, score, chosen: Number(k) === report.chosen_k,
  }));
  const columns = Object.keys(Object.values(report.crosstab)[0] ?? {});

  return (
    <>
      <h2 className="section">Customer segmentation</h2>
      <div className="grid-2">
        <Card
          title="How many segments?"
          hint={`Silhouette score per number of clusters (higher = better separated). ${report.chosen_k} was chosen automatically.`}
        >
          <ResponsiveContainer width="100%" height={220}>
            <BarChart data={silhouette} margin={{ top: 16, right: 8, bottom: 0, left: 0 }}>
              <CartesianGrid vertical={false} stroke="var(--line)" />
              <XAxis dataKey="k" />
              <YAxis width={40} />
              <Tooltip formatter={(v: number) => [v.toFixed(3), "Silhouette"]} />
              <Bar dataKey="score" radius={[2, 2, 0, 0]}>
                {silhouette.map((s) => <Cell key={s.k} fill={s.chosen ? "var(--accent)" : "var(--muted-soft)"} />)}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </Card>
        <Card
          title="Do segments match the real customer types?"
          hint={`The simulated shoppers have a hidden true type. Agreement (adjusted Rand index): ${report.adjusted_rand_index.toFixed(2)} on a scale where 0 is random and 1 is perfect. Columns are segment numbers.`}
        >
          <div className="table-wrap">
            <table>
              <thead>
                <tr><th>True type</th>{columns.map((c) => <th key={c} className="right">{c}</th>)}</tr>
              </thead>
              <tbody>
                {Object.entries(report.crosstab).map(([type, counts]) => {
                  const max = Math.max(...Object.values(counts));
                  return (
                    <tr key={type}>
                      <td>{type.replace("_", " ")}</td>
                      {columns.map((c) => (
                        <td key={c} className="right" style={{ fontWeight: counts[c] === max ? 700 : 400, color: counts[c] === 0 ? "var(--muted)" : undefined }}>
                          {counts[c]}
                        </td>
                      ))}
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </Card>
      </div>
    </>
  );
}
