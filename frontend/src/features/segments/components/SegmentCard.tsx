import { useNavigate } from "react-router-dom";

import { eurCents, num, OFFER_LABEL, pct, segmentColor } from "../../../shared/lib/format";
import type { Segment } from "../api";

export function SegmentCard({ segment }: { segment: Segment }) {
  const navigate = useNavigate();
  const p = segment.profile;
  const standsOut = Object.entries(p.category_index).sort((a, b) => b[1] - a[1]).slice(0, 3);
  const totalOffers = Object.values(segment.offer_mix).reduce((a, b) => a + b, 0);

  return (
    <section className="card segment" style={{ borderTopColor: segmentColor(segment.id) }}>
      <h2>{segment.name}</h2>
      <p className="hint">{segment.description}</p>
      <p className="segment-size">
        <strong>{num(segment.size)}</strong> customers · {pct(segment.share)} of the base
      </p>
      <dl className="stats compact">
        <div><dt>Visits / week</dt><dd>{p.visits_per_week.toFixed(2)}</dd></div>
        <div><dt>Basket</dt><dd>{eurCents(p.avg_basket_value)}</dd></div>
        <div><dt>Spend / week</dt><dd>{eurCents(p.weekly_spend)}</dd></div>
        <div><dt>On promotion</dt><dd>{pct(p.promo_share)}</dd></div>
        <div><dt>Premium</dt><dd>{pct(p.premium_share)}</dd></div>
        <div><dt>Weekend visits</dt><dd>{pct(p.weekend_share)}</dd></div>
      </dl>
      <h3>Buys more than average</h3>
      <ul className="plain">
        {standsOut.map(([category, index]) => (
          <li key={category}>{category} <span className="muted">×{(index / 100).toFixed(1)}</span></li>
        ))}
      </ul>
      <h3>Offers prepared ({num(totalOffers)})</h3>
      <ul className="plain">
        {Object.entries(segment.offer_mix).map(([type, n]) => (
          <li key={type}>{OFFER_LABEL[type] ?? type} <span className="muted">{num(n)}</span></li>
        ))}
      </ul>
      <p className="hint">Most offered: {segment.top_offered_products.join(", ")}</p>
      <button type="button" className="link" onClick={() => navigate(`/customers?segment=${segment.id}`)}>
        View these customers →
      </button>
    </section>
  );
}
