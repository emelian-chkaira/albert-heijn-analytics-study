import { useState } from "react";

import { num } from "../../../shared/lib/format";
import { Badge, Card, Loaded, Select } from "../../../shared/ui/ui";
import { type Risk, type RiskStatus, useRisks } from "../api";

const LABEL: Record<RiskStatus, string> = { stockout_risk: "Stock-out risk", ok: "OK", overstock: "Overstock" };
const TONE: Record<RiskStatus, string> = { stockout_risk: "bad", ok: "good", overstock: "warn" };

export function StockTable({ storeId, onPick }: { storeId: number; onPick: (risk: Risk) => void }) {
  const [status, setStatus] = useState("stockout_risk");
  const risks = useRisks(storeId || undefined, status || undefined);

  return (
    <Card
      title="Stock against forecast"
      hint="Weeks of cover = stock on hand ÷ forecast weekly demand. Under 2 weeks is a stock-out risk, over 6 is overstock. Stock levels are simulated. Click a row to see its forecast."
    >
      <div className="filters">
        <Select label="Show" value={status} onChange={setStatus}>
          <option value="stockout_risk">Stock-out risks</option>
          <option value="overstock">Overstock</option>
          <option value="">Everything</option>
        </Select>
      </div>
      <Loaded query={risks}>
        {(list) => (
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Store</th><th>Product</th><th>Category</th>
                  <th className="right">Stock</th><th className="right">Forecast 4 wk</th>
                  <th className="right">Weeks of cover</th><th>Status</th>
                </tr>
              </thead>
              <tbody>
                {list.slice(0, 40).map((r) => (
                  <tr key={`${r.store_id}-${r.product_id}`} className="clickable" onClick={() => onPick(r)}>
                    <td>{r.store}</td><td>{r.product}</td><td>{r.category}</td>
                    <td className="right">{num(r.stock_on_hand)}</td>
                    <td className="right">{num(r.forecast_4w)}</td>
                    <td className="right">{r.weeks_of_cover.toFixed(1)}</td>
                    <td><Badge tone={TONE[r.status]}>{LABEL[r.status]}</Badge></td>
                  </tr>
                ))}
              </tbody>
            </table>
            {list.length === 0 && <p className="state">Nothing in this group.</p>}
            {list.length > 40 && <p className="hint">Showing the 40 most urgent of {list.length}.</p>}
          </div>
        )}
      </Loaded>
    </Card>
  );
}
