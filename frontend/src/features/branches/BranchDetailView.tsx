import { Area, AreaChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";

import { eur, longDate, num, pct, shortDate } from "../../shared/lib/format";
import { Badge, Card, Loaded } from "../../shared/ui/ui";
import { type MixRow, useBranch } from "./api";

/** Bars of the branch's share, with an index against the network (100 = same). */
function MixList({ rows }: { rows: MixRow[] }) {
  const largest = Math.max(...rows.map((r) => r.share), 0.01);
  return (
    <ul className="bars index-bars">
      {rows.map((r) => (
        <li key={r.name} title={`Network share ${pct(r.network_share, 1)}`}>
          <span>{r.name}</span>
          <div><i style={{ width: `${(r.share / largest) * 100}%` }} /></div>
          <b className={r.index >= 125 ? "good" : r.index <= 80 ? "bad" : ""}>{r.index}</b>
        </li>
      ))}
    </ul>
  );
}

export function BranchDetailView({ id }: { id: number }) {
  const detail = useBranch(id);
  return (
    <Loaded query={detail}>
      {(d) => (
        <>
          <Card title={`${d.branch.city}: what stands out`} hint={`${d.branch.name}, ${num(d.branch.customers)} customers. Compared with the other branches.`}>
            <ul className="insights">{d.insights.map((text) => <li key={text}>{text}</li>)}</ul>
          </Card>
          <Card title="Weekly revenue" hint="Last 26 weeks">
            <ResponsiveContainer width="100%" height={180}>
              <AreaChart data={d.weekly_revenue} margin={{ top: 6, right: 8, bottom: 0, left: 0 }}>
                <CartesianGrid vertical={false} stroke="var(--line)" />
                <XAxis dataKey="week_start" tickFormatter={shortDate} minTickGap={40} />
                <YAxis width={44} tickFormatter={(v: number) => `€${Math.round(v / 1000)}k`} />
                <Tooltip formatter={(v: number) => [eur(v), "Revenue"]} labelFormatter={(l: string) => `Week of ${longDate(l)}`} />
                <Area dataKey="value" stroke="var(--accent)" fill="var(--accent-soft)" strokeWidth={2} />
              </AreaChart>
            </ResponsiveContainer>
          </Card>
          <Card title="Category mix" hint="Bar = share of this branch's sales. Number = index against the network.">
              <MixList rows={d.categories} />
          </Card>
          <Card title="Customer mix" hint="Bar = share of this branch's customers. Number = index against the network.">
              <MixList rows={d.segments} />
          </Card>
          <Card title="Stock to act on" hint="Cover = stock on hand divided by forecast weekly demand.">
            <div className="table-wrap">
              <table>
                <thead><tr><th>Product</th><th>Status</th><th className="right">On hand</th><th className="right">4-week forecast</th><th className="right">Cover (weeks)</th></tr></thead>
                <tbody>
                  {d.risks.map((r) => (
                    <tr key={r.product}>
                      <td>{r.product}</td>
                      <td><Badge tone={r.status === "stockout_risk" ? "bad" : "warn"}>{r.status === "stockout_risk" ? "may run out" : "surplus"}</Badge></td>
                      <td className="right">{num(r.stock_on_hand)}</td><td className="right">{num(r.forecast_4w)}</td>
                      <td className="right">{r.weeks_of_cover.toFixed(1)}</td>
                    </tr>
                  ))}
                  {d.risks.length === 0 && <tr><td colSpan={5}>No stock alerts.</td></tr>}
                </tbody>
              </table>
            </div>
          </Card>
          <Card title="Flyer preparation" hint="What this branch should add to the shelf for next week's flyer. Covers the high-demand case, minus stock on hand.">
            <div className="table-wrap">
              <table>
                <thead><tr><th>Flyer product</th><th className="right">Normal week</th><th className="right">With flyer</th><th className="right">On hand</th><th className="right">Order</th></tr></thead>
                <tbody>
                  {d.flyer_prep.map((p) => (
                    <tr key={p.product}>
                      <td>{p.product}</td><td className="right">{num(p.base_units)}</td><td className="right">{num(p.promo_units)}</td>
                      <td className="right">{num(p.stock_on_hand)}</td>
                      <td className="right"><strong>{p.order_units > 0 ? `+${num(p.order_units)}` : "enough"}</strong></td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </Card>
          <Card title="Best sellers, last 4 weeks">
            <div className="table-wrap">
              <table>
                <thead><tr><th>Product</th><th>Category</th><th className="right">Units</th><th className="right">Revenue</th></tr></thead>
                <tbody>
                  {d.top_products.map((p) => <tr key={p.product}><td>{p.product}</td><td>{p.category}</td><td className="right">{num(p.units)}</td><td className="right">{eur(p.revenue)}</td></tr>)}
                </tbody>
              </table>
            </div>
          </Card>
        </>
      )}
    </Loaded>
  );
}
