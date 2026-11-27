// The shopper's list. Remembered in this browser only; nothing is sent or ordered.

import { usePersisted } from "../../shared/lib/usePersisted";
import type { Deal } from "./deals";

export type Buyable = Pick<Deal, "id" | "barcode" | "name" | "size" | "price" | "regular">;
export interface ListLine extends Buyable { count: number }

const sum = (lines: ListLine[], value: (line: ListLine) => number) =>
  lines.reduce((total, line) => total + value(line), 0);

export function useShoppingList(week: string, deals: Deal[]) {
  // The week is part of the key: last week's prices no longer apply.
  const [saved, setLines] = usePersisted<ListLine[]>(`gi-list-${week}`, []);
  // Always today's price: the flyer can change after something was put on the list.
  const lines = saved.map((line) => ({ ...line, price: deals.find((d) => d.id === line.id)?.price ?? line.regular }));

  const change = ({ id, barcode, name, size, price, regular }: Buyable, step: number) =>
    setLines((current) => {
      if (!current.some((l) => l.id === id)) {
        return step > 0 ? [...current, { id, barcode, name, size, price, regular, count: step }] : current;
      }
      return current
        .map((l) => (l.id === id ? { ...l, count: l.count + step } : l))
        .filter((l) => l.count > 0);
    });

  return {
    lines,
    change,
    clear: () => setLines([]),
    countOf: (id: number) => lines.find((l) => l.id === id)?.count ?? 0,
    items: sum(lines, (l) => l.count),
    total: sum(lines, (l) => l.count * l.price),
    saved: sum(lines, (l) => l.count * (l.regular - l.price)),
  };
}

export type ShoppingList = ReturnType<typeof useShoppingList>;
