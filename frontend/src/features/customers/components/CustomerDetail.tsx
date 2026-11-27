import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";

import { eurCents, longDate, pct, segmentColor, shortDate } from "../../../shared/lib/format";
import { Card } from "../../../shared/ui/ui";
import type { CustomerDetail as Customer } from "../api";
import { OfferCard } from "./OfferCard";

function lastVisit(weeks: number): string {
  if (weeks >= 3) return `Last visit ${weeks} weeks ago: at risk of leaving.`;
  return weeks === 0 ? "Visited this week." : `Last visit ${weeks} week(s) ago.`;
}

export function CustomerDetail({ customer }: { customer: Customer }) {
  const shares = Object.entries(customer.category_shares).sort((a, b) => b[1] - a[1]).slice(0, 6);
  const largest = shares[0]?.[1] ?? 1;

  return (
    <>
      <Card>
        <h2>
          Customer {customer.id}
          <span className="pill" style={{ background: segmentColor(customer.segment_id) }}>{customer.segment}</span>
        </h2>
        <p className="hint">Home store: {customer.home_store}. {lastVisit(customer.recency_weeks)}</p>
        <dl className="stats">
          <div><dt>Spend / week</dt><dd>{eurCents(customer.weekly_spend)}</dd></div>
          <div><dt>Visits / week</dt><dd>{customer.visits_per_week.toFixed(2)}</dd></div>
          <div><dt>Average basket</dt><dd>{eurCents(customer.avg_basket_value)}</dd></div>
          <div><dt>Bought on promotion</dt><dd>{pct(customer.promo_share)}</dd></div>
          <div><dt>Premium products</dt><dd>{pct(customer.premium_share)}</dd></div>
        </dl>
      </Card>

      <Card title="Offers for next week" hint="Ranked by score. Each offer passed the stock and margin checks.">
        <div className="offer-grid">
          {customer.offers.map((o) => <OfferCard key={o.rank} offer={o} />)}
        </div>
        {customer.offers.length === 0 && <p className="state">No suitable offer this week.</p>}
      </Card>

      <Card title="This week's flyer, in this customer's order" hint="Everyone gets the same flyer. These items are sorted by how well they fit this customer, so the folder can be opened at the right page. Match = affinity from their own history, similar products and segment.">
        <div className="offer-grid">
          {customer.flyer.map((f) => (
            <div key={f.rank} className="offer">
              <strong>{f.product}</strong>
              <p className="muted small">{f.category}</p>
              <p>{eurCents(f.offer_price)} <s>{eurCents(f.regular_price)}</s> <span className="pill-discount">-{pct(f.discount)}</span></p>
              <p className="muted small">Match {pct(f.match)}</p>
            </div>
          ))}
        </div>
      </Card>

      <div className="grid-2">
        <Card title="Weekly spend" hint="Last 26 weeks">
          <ResponsiveContainer width="100%" height={200}>
            <BarChart data={customer.weekly_spend_series} margin={{ top: 4, right: 8, bottom: 0, left: 0 }}>
              <CartesianGrid vertical={false} stroke="var(--line)" />
              <XAxis dataKey="week_start" tickFormatter={shortDate} minTickGap={30} />
              <YAxis width={40} tickFormatter={(v: number) => `€${v}`} />
              <Tooltip
                formatter={(v: number) => [eurCents(v), "Spend"]}
                labelFormatter={(l: string) => `Week of ${longDate(l)}`}
              />
              <Bar dataKey="value" fill="var(--accent)" radius={[2, 2, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </Card>
        <Card title="Where the money goes" hint="Share of spend by category">
          <ul className="bars">
            {shares.map(([category, share]) => (
              <li key={category}>
                <span>{category}</span>
                <div><i style={{ width: `${(share / largest) * 100}%` }} /></div>
                <b>{pct(share)}</b>
              </li>
            ))}
          </ul>
        </Card>
      </div>

      <Card title="Most-bought products">
        <div className="table-wrap">
          <table>
            <thead>
              <tr><th>Product</th><th>Category</th><th className="right">Weeks bought</th><th className="right">Units</th></tr>
            </thead>
            <tbody>
              {customer.top_products.map((p) => (
                <tr key={p.product}>
                  <td>{p.product}</td><td>{p.category}</td>
                  <td className="right">{p.weeks_bought}</td><td className="right">{p.units}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>
    </>
  );
}
