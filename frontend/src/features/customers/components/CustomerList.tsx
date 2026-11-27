import { eurCents, segmentColor } from "../../../shared/lib/format";
import { Card, Loaded, Select } from "../../../shared/ui/ui";
import { useMeta } from "../../catalog";
import { useSegments } from "../../segments";
import { useCustomers } from "../api";

export const PAGE_SIZE = 15;

export interface ListState { segmentId: number; storeId: number; lapsing: boolean; page: number }

export function CustomerList({ state, onChange, selectedId, onSelect }: {
  state: ListState;
  onChange: (key: "segment" | "store" | "lapsing" | "page", value: number) => void;
  selectedId?: number;
  onSelect: (id: number) => void;
}) {
  const meta = useMeta();
  const segments = useSegments();
  const list = useCustomers({
    segment_id: state.segmentId || undefined,
    store_id: state.storeId || undefined,
    lapsing: state.lapsing,
    limit: PAGE_SIZE,
    offset: state.page * PAGE_SIZE,
  });

  return (
    <Card>
      <div className="filters">
        <Select label="Segment" value={state.segmentId} onChange={(v) => onChange("segment", Number(v))}>
          <option value={0}>All segments</option>
          {segments.data?.map((s) => <option key={s.id} value={s.id}>{s.name}</option>)}
        </Select>
        <Select label="Home store" value={state.storeId} onChange={(v) => onChange("store", Number(v))}>
          <option value={0}>All stores</option>
          {meta.data?.stores.map((s) => <option key={s.id} value={s.id}>{s.city}</option>)}
        </Select>
        <label className="check" htmlFor="filter-lapsing">
          <input
            id="filter-lapsing" type="checkbox" checked={state.lapsing}
            onChange={(e) => onChange("lapsing", e.target.checked ? 1 : 0)}
          />
          No visit for 3+ weeks
        </label>
      </div>
      <Loaded query={list}>
        {(data) => (
          <>
            <div className="table-wrap">
              <table>
                <thead>
                  <tr><th>Customer</th><th>Segment</th><th className="right">Spend / wk</th><th className="right">Last visit</th></tr>
                </thead>
                <tbody>
                  {data.items.map((c) => (
                    <tr
                      key={c.id}
                      className={`clickable ${c.id === selectedId ? "selected" : ""}`}
                      onClick={() => onSelect(c.id)}
                    >
                      <td>#{c.id}</td>
                      <td><i className="dot" style={{ background: segmentColor(c.segment_id) }} />{c.segment}</td>
                      <td className="right">{eurCents(c.weekly_spend)}</td>
                      <td className="right">{c.recency_weeks === 0 ? "this week" : `${c.recency_weeks} wk ago`}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <div className="pager">
              <button type="button" disabled={state.page === 0} onClick={() => onChange("page", state.page - 1)}>Previous</button>
              <span>
                {data.total === 0
                  ? "No customers"
                  : `${state.page * PAGE_SIZE + 1}–${Math.min((state.page + 1) * PAGE_SIZE, data.total)} of ${data.total}`}
              </span>
              <button type="button" disabled={(state.page + 1) * PAGE_SIZE >= data.total} onClick={() => onChange("page", state.page + 1)}>Next</button>
            </div>
          </>
        )}
      </Loaded>
    </Card>
  );
}
