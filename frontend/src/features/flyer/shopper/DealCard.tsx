import type { ReactNode } from "react";

import { eurCents } from "../../../shared/lib/format";
import { ProductImage } from "../../catalog";
import { type Deal, picture } from "../deals";
import type { ShoppingList } from "../useShoppingList";
import { AddButton, NutriScore } from "./Controls";

export function DealCard({ deal, list, note, stock, action, onOpen }: {
  deal: Deal; list: ShoppingList; note?: string; stock?: string; action?: ReactNode; onOpen: (deal: Deal) => void;
}) {
  return (
    <article className="deal-card">
      <button className="deal-image" onClick={() => onOpen(deal)} aria-label={`Details of ${deal.name}`}>
        <ProductImage barcode={deal.barcode} fallback={picture(deal.name)} />
        <NutriScore grade={deal.nutriscore} />
        {deal.label && <em className="deal-label">{deal.label}</em>}
      </button>
      <h4><button className="link-plain" onClick={() => onOpen(deal)}>{deal.name}</button></h4>
      {note && <p className="deal-note">{note}</p>}
      {stock && <p className="deal-stock">{stock}</p>}
      <footer>
        <div>
          <p className="deal-price"><strong>{eurCents(deal.price)}</strong> {deal.price < deal.regular && <s>{eurCents(deal.regular)}</s>}</p>
          <small>{deal.size || "per item"}</small>
        </div>
        {action ?? <AddButton deal={deal} list={list} />}
      </footer>
    </article>
  );
}
