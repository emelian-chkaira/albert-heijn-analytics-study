// The front of the Analytics tab: next week's offers as they stand, and the way to change them.

import { Link } from "react-router-dom";

import { eurCents } from "../../shared/lib/format";
import { ProductImage, useMeta } from "../catalog";
import { picture, toDeals, useFlyer, usePublished, weekRange } from "../flyer";
import "./overview.css";

export function NextFlyer() {
  const flyer = useFlyer();
  const meta = useMeta();
  const published = usePublished();
  const deals = flyer.data && meta.data ? toDeals(flyer.data, meta.data.products, published.data) : [];

  return (
    <section className="next-flyer" aria-label="Next week's flyer">
      <div className="next-flyer-text">
        <span>{flyer.data ? `Week of ${weekRange(flyer.data.week_start)}` : "Next week"}</span>
        <h2>Plan the next flyer</h2>
        <p>Pick a goal, drag offers in and out, and watch revenue and margin move before anything is printed.</p>
        <div>
          <Link className="go" to="/planner">Open the flyer planner</Link>
          <Link to="/flyer">See it as a shopper</Link>
        </div>
      </div>
      <ul className="next-flyer-offers">
        {deals.slice(0, 6).map((deal) => (
          <li key={deal.id}>
            {deal.label && <em>{deal.label}</em>}
            <div><ProductImage barcode={deal.barcode} fallback={picture(deal.name)} /></div>
            <strong>{deal.name}</strong>
            <b>{eurCents(deal.price)}</b>
          </li>
        ))}
        {flyer.isLoading && <li className="state">Loading offers…</li>}
        {flyer.error && <li className="state error">{flyer.error.message}</li>}
      </ul>
    </section>
  );
}
