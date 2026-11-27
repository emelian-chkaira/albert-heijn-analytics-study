import { eur, eurCents, longDate, num, pct } from "../../../shared/lib/format";
import { Badge, Card, Kpi } from "../../../shared/ui/ui";
import type { Flyer, FlyerItem } from "../api";

function FlyerCard({ item }: { item: FlyerItem }) {
  const driver = item.role === "margin driver";
  return (
    <article className="flyer-card">
      <header>
        <span className="rank">{item.rank}</span>
        <Badge tone={driver ? "good" : "warn"}>{item.role}</Badge>
      </header>
      <h3>{item.product}</h3>
      <p className="muted">{item.category}{item.quantity ? ` · ${item.quantity}` : ""}</p>
      <p className="price">
        <strong>{eurCents(item.offer_price)}</strong>
        <s>{eurCents(item.regular_price)}</s>
        <span className="pill-discount">-{pct(item.discount)}</span>
      </p>
      <dl className="mini">
        <div><dt>Expected units</dt><dd>{num(item.promo_units)} <small>({pct(item.uplift)} more)</small></dd></div>
        <div>
          <dt>{driver ? "Extra margin" : "Margin cost"}</dt>
          <dd className={driver ? "good" : "warn"}>{eur(item.extra_margin)}</dd>
        </div>
      </dl>
      {item.best_segment && (
        <p className="muted small">Best fit: {item.best_segment} ({pct(item.best_segment_share)} have it in their top 3)</p>
      )}
      <details>
        <summary>Why this item and this discount</summary>
        <p className="small">{item.reason}</p>
        <table className="ladder">
          <thead><tr><th>Discount</th><th className="right">Units</th><th className="right">Extra margin</th></tr></thead>
          <tbody>
            {item.ladder.map((step) => (
              <tr key={step.discount} className={step.discount === item.discount ? "picked" : ""}>
                <td>{pct(step.discount)}</td>
                <td className="right">{num(step.units)}</td>
                <td className="right">{step.extra_margin === null ? "not allowed (below cost + 5%)" : eur(step.extra_margin)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </details>
    </article>
  );
}

export default function PlannerView({ flyer: f }: { flyer: Flyer }) {
  return (
    <>
      <div className="kpi-grid">
        <Kpi label="Flyer week" value={`from ${longDate(f.week_start)}`} note={`${f.summary.items} products`} />
        <Kpi
          label="Net extra gross margin"
          value={eur(f.summary.extra_margin)}
          note={`+${eur(f.summary.driver_margin)} from ${f.summary.margin_drivers} margin drivers, -${eur(f.summary.builder_margin_cost)} from ${f.summary.traffic_builders} traffic builders`}
          tone={f.summary.extra_margin >= 0 ? "good" : "bad"}
        />
        <Kpi label="Expected extra revenue" value={eur(f.summary.extra_revenue)} note={`${num(f.summary.extra_units)} extra units`} />
        <Kpi label="Branch orders to place" value={`${num(f.summary.branch_order_units)} units`} note="to cover high demand" />
      </div>
      <Card
        title="This week's picks"
        hint="Margin drivers earn extra margin even after the discount. Traffic builders win clearly more volume at a small margin cost and only fill slots the margin drivers could not. Numbers are model estimates for the whole network, not promises."
      >
        <div className="flyer-grid">
          {f.items.map((item) => <FlyerCard key={item.product_id} item={item} />)}
        </div>
      </Card>
      <Card title="Left out, and why" hint="Every product not in the flyer has a reason. Blocked products were promoted recently, so promoting them again would teach customers to wait for a discount.">
        <div className="table-wrap">
          <table>
            <thead><tr><th>Product</th><th>Reason</th></tr></thead>
            <tbody>
              {f.excluded.map((e) => <tr key={e.product}><td>{e.product}</td><td>{e.reason}</td></tr>)}
            </tbody>
          </table>
        </div>
      </Card>
    </>
  );
}
