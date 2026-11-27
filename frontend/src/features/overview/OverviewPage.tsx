import { Link } from "react-router-dom";
import { Area, AreaChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";

import { eur, longDate, num, pct, shortDate, signedPct } from "../../shared/lib/format";
import { Card, Kpi, Loaded, PageHeader } from "../../shared/ui/ui";
import { useMeta } from "../catalog";
import { useOverview } from "./api";

export default function OverviewPage() {
  const overview = useOverview();
  const meta = useMeta();

  return (
    <>
      <PageHeader title="Overview">
        What sold, what will sell in the next four weeks, and which customers to talk to.
      </PageHeader>
      <section className="promo-banner">
        <div>
          <h2>Next week's flyer is ready</h2>
          <p>Browse it as a shopper: offers, personal deals, a shopping list and a practice pick-up order.</p>
        </div>
        <Link to="/flyer">Open the flyer</Link>
      </section>
      <Loaded query={overview}>
        {(o) => {
          const growth = o.revenue_4w / o.revenue_prev_4w - 1;
          const improvement = 1 - o.model_wape / o.naive_wape;
          return (
            <>
              <div className="kpi-grid">
                <Kpi
                  label="Revenue, last 4 weeks"
                  value={eur(o.revenue_4w)}
                  note={`${signedPct(growth)} vs previous 4 weeks`}
                  tone={growth >= 0 ? "good" : "bad"}
                />
                <Kpi
                  label="Forecast, next 4 weeks"
                  value={`${num(o.forecast_units_4w)} units`}
                  note={`${num(o.units_4w)} units sold in the last 4`}
                />
                <Kpi
                  label="Forecast error (WAPE)"
                  value={pct(o.model_wape, 1)}
                  note={`${pct(improvement)} lower than the naive forecast (${pct(o.naive_wape, 1)})`}
                  tone="good"
                />
                <Kpi
                  label="Stock alerts"
                  value={`${o.stockout_risks} at risk`}
                  note={`${o.overstocks} overstocked store-products`}
                  tone="warn"
                />
                <Kpi
                  label="Active customers, last 4 weeks"
                  value={num(o.active_customers_4w)}
                  note={`of ${num(o.customers)} known customers`}
                />
                <Kpi
                  label="Personal offers ready"
                  value={num(o.offers)}
                  note={`across ${o.segments} customer segments`}
                />
              </div>

              <Card title="Weekly revenue" hint={`Last 26 weeks, all stores. Latest week starts ${longDate(o.last_week)}.`}>
                <ResponsiveContainer width="100%" height={260}>
                  <AreaChart data={o.weekly_revenue} margin={{ top: 8, right: 16, bottom: 0, left: 8 }}>
                    <CartesianGrid vertical={false} stroke="var(--line)" />
                    <XAxis dataKey="week_start" tickFormatter={shortDate} minTickGap={40} />
                    <YAxis tickFormatter={(v: number) => `€${Math.round(v / 1000)}k`} width={48} />
                    <Tooltip
                      formatter={(v: number) => [eur(v), "Revenue"]}
                      labelFormatter={(l: string) => `Week of ${longDate(l)}`}
                    />
                    <Area dataKey="value" stroke="var(--accent)" fill="var(--accent-soft)" strokeWidth={2} />
                  </AreaChart>
                </ResponsiveContainer>
              </Card>
            </>
          );
        }}
      </Loaded>

      <Loaded query={meta}>
        {(m) => (
          <Card
            title="Stores in this analysis"
            hint={`${m.stores.length} real Albert Heijn stores from OpenStreetMap and ${m.products.length} real products from Open Food Facts, ${m.real_prices} of them with a shelf price recorded in a store. The shoppers and their receipts are simulated.`}
          >
            <div className="table-wrap">
              <table>
                <thead><tr><th>Store</th><th>City</th><th>Address</th></tr></thead>
                <tbody>
                  {m.stores.map((s) => (
                    <tr key={s.id}><td>{s.name}</td><td>{s.city}</td><td>{s.street}, {s.postcode}</td></tr>
                  ))}
                </tbody>
              </table>
            </div>
          </Card>
        )}
      </Loaded>

      <div className="grid-3">
        <Card title="Analyse every branch">
          <p>Each branch next to the network: trend, category and customer mix, stock alerts and what to prepare for the flyer.</p>
          <Link to="/branches">Open the branches →</Link>
        </Card>
        <Card title="Plan the weekly flyer">
          <p>The demand model picks the products and discounts that add the most margin, with the reason for every choice and for every product left out.</p>
          <Link to="/flyer">See next week's flyer →</Link>
        </Card>
        <Card title="1. Forecast demand">
          <p>One model predicts units for every store and product, four weeks ahead, with an uncertainty range and a stock-risk list.</p>
          <Link to="/forecast">Open the forecast →</Link>
        </Card>
        <Card title="2. Understand customers">
          <p>Customers are grouped by how they shop each week: what they buy, how often, and how much they react to promotions.</p>
          <Link to="/segments">See the segments →</Link>
        </Card>
        <Card title="3. Make personal offers">
          <p>Each customer gets up to three offers, checked against stock and margin, with the reason written next to it.</p>
          <Link to="/customers">Browse customers →</Link>
        </Card>
      </div>
    </>
  );
}
