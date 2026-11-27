// The flyer as a shopper would see it: banner, departments, deal cards and a shopping list.

import { useState } from "react";
import { Link } from "react-router-dom";

import { eurCents } from "../../../shared/lib/format";
import type { Product, Store } from "../../catalog";
import { type Flyer, useFlyerOrders, usePublished } from "../api";
import {
  categoryIcon, type Deal, departmentId, departmentsOf, picture, toDeal, toDeals, weekRange,
} from "../deals";
import { useShoppingList } from "../useShoppingList";
import { DealCard } from "./DealCard";
import { DealDialog } from "./DealDialog";
import { HeroCarousel, type Slide } from "./HeroCarousel";
import { ListDrawer } from "./ListDrawer";
import { PersonalDeals } from "./PersonalDeals";
import { useScrollSpy } from "./useScrollSpy";
import { useShopper } from "./useShopper";

const FILTERS: { key: string; label: string; test: (d: Deal) => boolean }[] = [
  { key: "all", label: "Everything", test: () => true },
  { key: "healthy", label: "Nutri-Score A and B", test: (d) => d.nutriscore === "A" || d.nutriscore === "B" },
  { key: "cheap", label: "Under €1.50", test: (d) => d.price < 1.5 },
  { key: "big", label: "20% off or more", test: (d) => d.discount >= 0.2 },
];

const goTo = (id: string) => document.getElementById(id)?.scrollIntoView({ behavior: "smooth", block: "start" });

export default function ShopperFlyer({ flyer, products, stores }: { flyer: Flyer; products: Product[]; stores: Store[] }) {
  const period = weekRange(flyer.week_start);
  const published = usePublished();
  const deals = toDeals(flyer, products, published.data);
  const list = useShoppingList(flyer.week_start, deals);
  const shopper = useShopper();
  const store = stores.find((s) => s.id === shopper.storeId) ?? stores[0];
  const stock = useFlyerOrders(store.id);
  const [aisle, setAisle] = useState<"offers" | "all">("offers");
  const [search, setSearch] = useState("");
  const [filter, setFilter] = useState("all");
  const [open, setOpen] = useState<Deal>();
  const [showList, setShowList] = useState(false);

  const term = search.trim().toLowerCase();
  const active = FILTERS.find((f) => f.key === filter)!;
  const range = aisle === "offers"
    ? deals
    : products.map((p) => deals.find((d) => d.id === p.id) ?? toDeal(p));
  const shown = range.filter(
    (d) => active.test(d) && `${d.name} ${d.brand} ${d.category}`.toLowerCase().includes(term),
  );
  const departments = departmentsOf(shown);
  const current = useScrollSpy(departments.map(departmentId));

  const best = [...deals].sort((a, b) => (b.regular - b.price) - (a.regular - a.price))[0];
  // The planner's branch forecast, told to shoppers: expected demand above what is on the shelf.
  const runningLow = (id: number) =>
    stock.data?.some((o) => o.product_id === id && o.stock_on_hand < o.promo_units) ? "Selling fast at your branch" : undefined;
  const maxDiscount = Math.max(...deals.map((d) => d.discount));
  const slides: Slide[] = [
    {
      title: "This week's deals", text: `${deals.length} offers, valid ${period}.`,
      badge: `up to ${Math.round(maxDiscount * 100)}% off`, art: "🛒",
      action: "See all offers", onAction: () => goTo("departments"),
    },
    ...(best ? [{
      title: best.name, photo: best.barcode, text: `Biggest saving of the week: ${eurCents(best.regular - best.price)} on each.`,
      badge: `now ${eurCents(best.price)}`, art: picture(best.name),
      action: "View deal", onAction: () => setOpen(best),
    }] : []),
    {
      title: "Picked for you", text: "Deals chosen from what you usually buy.",
      badge: "your deals", art: "🎁", action: "Show my deals", onAction: () => goTo("your-deals"),
    },
  ];

  return (
    <div className="shop">
      <div className="shop-bar">
        <input
          type="search" value={search} onChange={(e) => setSearch(e.target.value)}
          placeholder="Search this week's offers" aria-label="Search this week's offers"
        />
        <label className="branch-pick">
          <span aria-hidden="true">📍</span>
          <select aria-label="Your branch" value={store.id} onChange={(e) => shopper.setStoreId(Number(e.target.value))}>
            {stores.map((s) => <option key={s.id} value={s.id}>{s.city}, {s.street}</option>)}
          </select>
        </label>
        <button className="basket" onClick={() => setShowList(true)}>
          <span aria-hidden="true">🧺</span> My list
          <b>{list.items}</b>
          <strong>{eurCents(list.total)}</strong>
        </button>
      </div>

      <div className="shop-title">
        <h2>This week's offers</h2>
        <span className="date-pill">{period}</span>
      </div>

      {published.data && (
        <p className="published-note">Showing the flyer published from the <Link to="/planner">Flyer planner</Link>.</p>
      )}

      <HeroCarousel slides={slides} />

      <PersonalDeals deals={deals} products={products} store={store} list={list} shopper={shopper} onOpen={setOpen} />

      <div className="segmented aisle" role="group" aria-label="What to browse">
        <button className={aisle === "offers" ? "on" : ""} aria-pressed={aisle === "offers"} onClick={() => setAisle("offers")}>
          Offers ({deals.length})
        </button>
        <button className={aisle === "all" ? "on" : ""} aria-pressed={aisle === "all"} onClick={() => setAisle("all")}>
          All products ({products.length})
        </button>
      </div>

      <div className="chips filters-row" role="group" aria-label="Filter offers">
        {FILTERS.filter((f) => range.some(f.test)).map((f) => (
          <button key={f.key} className={filter === f.key ? "on" : ""} aria-pressed={filter === f.key} onClick={() => setFilter(f.key)}>
            {f.label}
          </button>
        ))}
      </div>

      <div className="shop-body" id="departments">
        <nav className="dept-nav" aria-label="Offers per department">
          <strong>{aisle === "offers" ? "Offers per department" : "Departments"}</strong>
          {departments.map((c) => (
            <button
              key={c} className={current === departmentId(c) ? "on" : ""} onClick={() => goTo(departmentId(c))}
            >
              <span aria-hidden="true">{categoryIcon(c)}</span> {c}
              <small>{shown.filter((d) => d.category === c).length}</small>
            </button>
          ))}
        </nav>
        <div className="dept-sections">
          {!shown.length && <p className="state">Nothing matches. Try another word or filter.</p>}
          {departments.map((c) => (
            <section key={c} id={departmentId(c)}>
              <h3>{c}</h3>
              <div className="deal-grid">
                {shown.filter((d) => d.category === c).map((deal) => (
                  <DealCard key={deal.id} deal={deal} list={list} onOpen={setOpen} stock={runningLow(deal.id)} />
                ))}
              </div>
            </section>
          ))}
          <button className="to-top" onClick={() => window.scrollTo({ top: 0, behavior: "smooth" })}>↑ Back to top</button>
        </div>
      </div>

      <p className="mockup-note">
        Study mock-up. This is not an Albert Heijn website and nothing can be ordered. Offers come from this
        project's own models on simulated shoppers; stock is simulated and some regular prices are estimates.
        Branch locations © OpenStreetMap contributors. Product photos by{" "}
        <a href="https://world.openfoodfacts.org" target="_blank" rel="noreferrer">Open Food Facts</a> contributors, CC BY-SA 3.0.
      </p>

      {open && <DealDialog deal={open} period={period} list={list} onClose={() => setOpen(undefined)} />}
      {showList && (
        <ListDrawer list={list} shopper={shopper} store={store} weekStart={flyer.week_start} onClose={() => setShowList(false)} />
      )}
    </div>
  );
}
