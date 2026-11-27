import { segmentColor } from "../../../shared/lib/format";
import { Card } from "../../../shared/ui/ui";
import type { Segment } from "../api";

/** Background for an index cell: green above 100 (over-buys), red below. */
function indexColor(index: number): string {
  const strength = Math.round(Math.min(Math.abs(index - 100) / 150, 1) * 55);
  const colour = index >= 100 ? "var(--good)" : "var(--bad)";
  return `color-mix(in srgb, ${colour} ${strength}%, transparent)`;   // follows the theme
}

export function CategoryHeatTable({ segments }: { segments: Segment[] }) {
  const categories = Object.keys(segments[0]?.profile.category_index ?? {});
  return (
    <Card
      title="What each segment buys"
      hint="Index of spend share per category. 100 = the average customer, 200 = twice the average share."
    >
      <div className="table-wrap">
        <table className="heat">
          <thead>
            <tr><th>Segment</th>{categories.map((c) => <th key={c} className="right">{c}</th>)}</tr>
          </thead>
          <tbody>
            {segments.map((s) => (
              <tr key={s.id}>
                <td><i className="dot" style={{ background: segmentColor(s.id) }} />{s.name}</td>
                {categories.map((c) => (
                  <td key={c} className="right" style={{ background: indexColor(s.profile.category_index[c]) }}>
                    {s.profile.category_index[c]}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </Card>
  );
}
