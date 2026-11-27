import { eurCents, OFFER_LABEL, pct } from "../../../shared/lib/format";
import { Badge } from "../../../shared/ui/ui";
import type { Offer } from "../api";

const TONE: Record<string, string> = { cross_sell: "info", lapsed_favourite: "warn", win_back: "bad" };

export function OfferCard({ offer }: { offer: Offer }) {
  return (
    <article className="offer">
      <header>
        <Badge tone={TONE[offer.offer_type]}>{OFFER_LABEL[offer.offer_type]}</Badge>
        <span className="muted">#{offer.rank}</span>
      </header>
      <h3>{offer.product}</h3>
      <p className="muted small">{offer.brand}{offer.quantity ? ` · ${offer.quantity}` : ""}</p>
      <p className="price">
        <strong>{eurCents(offer.offer_price)}</strong>
        <s>{eurCents(offer.base_price)}</s>
        <span className="discount">−{pct(offer.discount)}</span>
      </p>
      <p className="reason">{offer.reason}</p>
    </article>
  );
}
