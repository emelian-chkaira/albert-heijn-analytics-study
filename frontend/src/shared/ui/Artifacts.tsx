// The results of an analysis or an analyst answer: tables, charts and heatmaps.
import { short } from "../lib/measures";
import { DataTable } from "./DataTable";
import { type ChartSpec, SpecChart } from "./SpecChart";
import { Card } from "./ui";

export type Artifact =
  | { type: "table"; title: string; columns: string[]; rows: Record<string, string | number | boolean | null>[] }
  | ChartSpec
  | { type: "heatmap"; title: string; rows: string[]; columns: string[]; values: (number | null)[][] };

function Heatmap({ rows, columns, values }: { rows: string[]; columns: string[]; values: (number | null)[][] }) {
  const all = values.flat().filter((v): v is number => v !== null);
  const max = Math.max(...all.map(Math.abs), 1e-9);
  return (
    <div className="table-wrap">
      <table className="heat compact-cells">
        <thead>
          <tr>
            <th />
            {columns.map((c) => <th key={c} className="right">{c}</th>)}
          </tr>
        </thead>
        <tbody>
          {rows.map((row, i) => (
            <tr key={row}>
              <th scope="row">{row}</th>
              {values[i].map((v, j) => (
                <td
                  key={columns[j]}
                  className="right"
                  style={v === null ? undefined : {
                    background: `color-mix(in srgb, var(${v < 0 ? "--bad" : "--accent"}) ${Math.round((Math.abs(v) / max) * 55)}%, var(--surface))`,
                  }}
                >
                  {v === null ? "" : short(v)}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export function Artifacts({ items }: { items: Artifact[] }) {
  return (
    <>
      {items.map((item, i) => (
        <Card key={`${item.title}-${i}`} title={item.title}>
          {item.type === "table" && <DataTable columns={item.columns} rows={item.rows} />}
          {item.type === "chart" && <SpecChart spec={item} />}
          {item.type === "heatmap" && <Heatmap rows={item.rows} columns={item.columns} values={item.values} />}
        </Card>
      ))}
    </>
  );
}
