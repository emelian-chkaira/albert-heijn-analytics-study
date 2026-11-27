// Small pieces shared by the cards, the dialog and the shopping list.

import type { Buyable, ShoppingList } from "../useShoppingList";

export function AddButton({ deal, list }: { deal: Buyable; list: ShoppingList }) {
  const count = list.countOf(deal.id);
  if (!count) {
    return (
      <button className="add" onClick={() => list.change(deal, 1)} aria-label={`Add ${deal.name} to your list`}>+</button>
    );
  }
  return (
    <span className="stepper">
      <button onClick={() => list.change(deal, -1)} aria-label={`One ${deal.name} less`}>−</button>
      <b aria-live="polite">{count}</b>
      <button onClick={() => list.change(deal, 1)} aria-label={`One ${deal.name} more`}>+</button>
    </span>
  );
}

export function NutriScore({ grade }: { grade: string }) {
  if (!grade) return null;
  return <span className={`nutri nutri-${grade.toLowerCase()}`} title={`Nutri-Score ${grade}`}>Nutri-Score <b>{grade}</b></span>;
}
