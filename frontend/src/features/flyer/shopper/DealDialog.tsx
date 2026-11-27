import { eurCents } from "../../../shared/lib/format";
import { ProductImage } from "../../catalog";
import { type Deal, picture } from "../deals";
import type { ShoppingList } from "../useShoppingList";
import { AddButton, NutriScore } from "./Controls";
import { Overlay } from "../../../shared/ui/Overlay";

export function DealDialog({ deal, period, list, onClose }: {
  deal: Deal; period: string; list: ShoppingList; onClose: () => void;
}) {
  return (
    <Overlay label={deal.name} onClose={onClose}>
      <div className="dialog-image"><ProductImage barcode={deal.barcode} fallback={picture(deal.name)} /></div>
      {deal.label && <em className="deal-label static">{deal.label}</em>}
      <h2>{deal.name}</h2>
      <p className="muted">{[deal.brand, deal.size, deal.category].filter(Boolean).join(" · ")}</p>
      <p className="deal-price big"><strong>{eurCents(deal.price)}</strong> {deal.label && <s>{eurCents(deal.regular)}</s>}</p>
      {deal.label && <p>You save {eurCents(deal.regular - deal.price)} on each, valid {period}.</p>}
      <NutriScore grade={deal.nutriscore} />
      <p className="muted small">
        {deal.priceSource === "open_prices"
          ? "Regular price taken from the Open Prices open data set."
          : "Regular price is an estimate made for this study project."}
      </p>
      <div className="row-between">
        <span>Add to your list</span>
        <AddButton deal={deal} list={list} />
      </div>
    </Overlay>
  );
}
