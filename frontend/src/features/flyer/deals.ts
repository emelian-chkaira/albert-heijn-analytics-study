// What a shopper sees: the flyer's numbers turned into deal cards.
// A label never promises more than the price change really is.

import { eurCents } from "../../shared/lib/format";
import type { Product } from "../catalog";
import type { Flyer, Published } from "./api";

export interface Deal {
  id: number; barcode: string; name: string; brand: string; category: string; size: string; nutriscore: string;
  regular: number; price: number; discount: number; label: string;
  priceSource: "open_prices" | "estimated";
}

export function dealLabel(regular: number, price: number, discount: number): string {
  const saving = regular - price;
  if (saving >= 0.4) return `${eurCents(saving)} off`;
  if (price < 1.5) return `now ${eurCents(price)}`;
  // Rounding to whole cents can make the real percentage a little smaller than planned.
  return saving / regular >= discount - 0.0005 ? `${Math.round(discount * 100)}% off` : `${eurCents(saving)} off`;
}

/** Pack sizes in the open data are free text and sometimes just a number: hide those. */
export const packSize = (quantity: string) => (/^\d+$/.test(quantity.trim()) ? "" : quantity);

/** Any product as a card. Without a lower price there is no label and no struck-through price. */
export function toDeal(product: Product, price = product.base_price, discount = 0): Deal {
  return {
    id: product.id,
    barcode: product.barcode,
    name: product.name,
    brand: product.brand,
    category: product.category,
    size: packSize(product.quantity),
    nutriscore: product.nutriscore,
    regular: product.base_price,
    price,
    discount,
    label: price < product.base_price ? dealLabel(product.base_price, price, discount) : "",
    priceSource: product.price_source,
  };
}

/**
 * Next week's offers: the draft published from the planner if there is one,
 * otherwise the model's picks plus the promotions already on the calendar.
 */
export function toDeals(flyer: Flyer, products: Product[], published?: Published | null): Deal[] {
  const byId = new Map(products.map((p) => [p.id, p]));
  const rows = published?.week_start === flyer.week_start ? published.items : [...flyer.items, ...flyer.planned];
  return rows.flatMap((row) => {
    const product = byId.get(row.product_id);
    return product ? [toDeal(product, row.offer_price, row.discount)] : [];
  });
}

// Stand-ins (system emoji) for the few products without a photo.
const BY_NAME: [RegExp, string][] = [
  [/aardbei(en)?$/i, "🍓"], [/banan/i, "🍌"], [/avocado/i, "🥑"], [/tomaat/i, "🍅"], [/paddenstoel/i, "🍄"],
  [/boerenkool|romaine/i, "🥬"], [/croissant/i, "🥐"], [/puntjes/i, "🥖"], [/volkoren(brood)?$/i, "🍞"],
  [/melk|oatly/i, "🥛"], [/kaas jong/i, "🧀"], [/boter$/i, "🧈"], [/eieren/i, "🥚"], [/yog/i, "🥣"],
  [/kipfilet/i, "🍗"], [/gehakt|braadworst/i, "🥩"], [/lachs/i, "🐟"], [/beenham/i, "🍖"],
  [/hummus|pindakaas/i, "🫙"], [/tofu|rulstuk/i, "🫘"], [/burger/i, "🍔"], [/penne|bami/i, "🍝"], [/snelkook/i, "🍚"],
  [/soep/i, "🍲"], [/olijfolie/i, "🫒"], [/saus/i, "🥫"], [/muesli|granola|haver/i, "🥣"], [/hagelslag|chocola/i, "🍫"],
  [/koek/i, "🍪"], [/chips/i, "🥔"], [/noten/i, "🥜"], [/ijs/i, "🍦"], [/water/i, "💧"], [/sap/i, "🧃"],
  [/pads/i, "☕"], [/munt/i, "🌿"], [/brouwers/i, "🍺"], [/pizza/i, "🍕"], [/sandwich/i, "🥪"], [/wrap/i, "🌯"],
  [/couscous/i, "🧆"],
];

export const picture = (name: string) => BY_NAME.find(([pattern]) => pattern.test(name))?.[1] ?? "🛒";

const CATEGORY_ICON: Record<string, string> = {
  Produce: "🥕", "Meat & fish": "🥩", "Plant-based": "🌱", "Ready meals": "🍱", "Dairy & eggs": "🥛",
  Bakery: "🥖", Snacks: "🍿", Breakfast: "🥣", Pantry: "🥫", Beverages: "🧃",
};
// The order departments appear in, fresh first, like walking through a shop.
const DEPARTMENTS = Object.keys(CATEGORY_ICON);

export const categoryIcon = (category: string) => CATEGORY_ICON[category] ?? "🛒";

export const departmentsOf = (deals: Deal[]) =>
  DEPARTMENTS.filter((c) => deals.some((d) => d.category === c));

export const departmentId = (category: string) => `dept-${category.toLowerCase().replace(/[^a-z]+/g, "-")}`;

/** "9 – 15 Nov" for the week starting on the given Monday. */
export function weekRange(weekStart: string): string {
  const start = new Date(`${weekStart}T00:00:00`);
  const end = new Date(start);
  end.setDate(end.getDate() + 6);
  const month = new Intl.DateTimeFormat("en-GB", { month: "short" });
  const from = start.getMonth() === end.getMonth() ? `${start.getDate()}` : `${start.getDate()} ${month.format(start)}`;
  return `${from} – ${end.getDate()} ${month.format(end)}`;
}

/** The first four days of the flyer week, as pick-up choices. */
export function pickupDays(weekStart: string): string[] {
  const format = new Intl.DateTimeFormat("en-GB", { weekday: "short", day: "numeric", month: "short" });
  return [0, 1, 2, 3].map((offset) => {
    const day = new Date(`${weekStart}T00:00:00`);
    day.setDate(day.getDate() + offset);
    return format.format(day);
  });
}
