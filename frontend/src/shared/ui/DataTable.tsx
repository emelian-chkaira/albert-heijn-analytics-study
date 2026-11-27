// A table for rows whose columns are only known at run time.
type Cell = string | number | boolean | null;

function show(value: Cell): string {
  if (value === null || value === undefined) return "–";
  if (typeof value === "number") {
    if (Number.isInteger(value)) return value.toLocaleString("en-GB", { useGrouping: Math.abs(value) >= 10000 });
    if (value !== 0 && Math.abs(value) < 0.001) return value.toExponential(2);
    return value.toLocaleString("en-GB", { maximumFractionDigits: Math.abs(value) < 1 ? 4 : 2 });
  }
  if (typeof value === "boolean") return value ? "yes" : "no";
  return /^\d{4}-\d{2}-\d{2}T00:00:00/.test(value) ? value.slice(0, 10) : value;
}

export function DataTable({ columns, rows, limit = 100 }: {
  columns: string[]; rows: Record<string, Cell>[]; limit?: number;
}) {
  if (!rows.length) return <p className="state">No rows.</p>;
  return (
    <>
      <div className="table-wrap tall">
        <table>
          <thead>
            <tr>
              {columns.map((c) => (
                <th key={c} className={typeof rows[0][c] === "number" ? "right" : ""}>{c.replaceAll("_", " ")}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {rows.slice(0, limit).map((row, i) => (
              <tr key={i}>
                {columns.map((c) => (
                  <td key={c} className={typeof row[c] === "number" ? "right" : ""}>{show(row[c])}</td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {rows.length > limit && <p className="hint">Showing {limit} of {rows.length} rows.</p>}
    </>
  );
}
