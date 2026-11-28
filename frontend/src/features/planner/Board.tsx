// Step 2: arrange the flyer. Offers on the left, the shelf of other products on the right;
// drag between them, onto another week, or use the buttons.

import { useState } from "react";

import { eur, eurCents, num, pct } from "../../shared/lib/format";
import { ProductImage } from "../catalog";
import { dealLabel, picture, weekRange } from "../flyer";
import type { Entry, Week } from "./api";
import { dropZone, startDrag } from "./drag";
import type { PlannerSettings } from "./useSettings";

const IN_FLYER = ["picked", "pinned", "planned"];
const STATUS_LABEL = { picked: "Suggested", pinned: "Your choice", planned: "On calendar", available: "Available", blocked: "Left out" };
const SORTS = {
  score: { label: "Best fit first", by: () => 0 },   // the order the planner already gives
  revenue: { label: "Most extra revenue", by: (a: Entry, b: Entry) => b.extra_revenue - a.extra_revenue },
  margin: { label: "Best net margin", by: (a: Entry, b: Entry) => b.net_margin - a.net_margin },
};

export const inFlyer = (week: Week) => week.entries.filter((e) => IN_FLYER.includes(e.status));

interface Props { week: Week; weeks: string[]; barcodes: Map<number, string>; planner: PlannerSettings }

function Photo({ entry, barcodes }: { entry: Entry; barcodes: Map<number, string> }) {
  return <div className="plan-photo"><ProductImage barcode={barcodes.get(entry.product_id) ?? ""} fallback={picture(entry.name)} /></div>;
}

function Offer({ entry, week, weeks, barcodes, planner }: Props & { entry: Entry }) {
  const fixed = entry.status === "planned";
  const start = week.week_start;
  return (
    <article className={`plan-card ${entry.status}`} draggable={!fixed}
      onDragStart={(e) => startDrag(e, { product: entry.product_id, discount: entry.discount, from: "flyer", week: start })}>
      <em className="sticker">{dealLabel(entry.base_price, entry.offer_price, entry.discount)}</em>
      <Photo entry={entry} barcodes={barcodes} />
      <h4>{entry.name}</h4>
      <p className="plan-price">
        <strong>{eurCents(entry.offer_price)}</strong> <s>{eurCents(entry.base_price)}</s>
        <span className={`tag ${entry.status}`}>{STATUS_LABEL[entry.status]}</span>
      </p>
      <div className="depth" role="group" aria-label={`Discount for ${entry.name}`}>
        {entry.ladder.map((step) => (
          <button
            key={step.discount} disabled={fixed || !step.allowed}
            className={Math.abs(step.discount - entry.discount) < 0.001 ? "on" : ""}
            title={`${num(step.units)} units, net margin ${eur(step.net_margin)}`}
            onClick={() => planner.pin(start, entry.product_id, step.discount)}
          >
            {pct(step.discount)}
          </button>
        ))}
      </div>
      <dl>
        <div><dt>Extra units</dt><dd>{num(entry.extra_units)}</dd></div>
        <div><dt>Extra revenue</dt><dd>{eur(entry.extra_revenue)}</dd></div>
        <div><dt>Net margin</dt><dd className={entry.net_margin >= 0 ? "good" : "bad"}>{eur(entry.net_margin)}</dd></div>
      </dl>
      <p className="plan-flags">
        {entry.events.map((e) => <span key={e} className="tag event">{e} +{pct(entry.event_lift)}</span>)}
        {entry.overstock_share >= 0.2 && <span className="tag surplus">Surplus stock</span>}
        {entry.stockout_share >= 0.2 && <span className="tag short">May run out</span>}
        {entry.order_late && !fixed && <span className="tag short">Order date passed</span>}
      </p>
      {!fixed && (
        <footer>
          {entry.status === "pinned"
            ? <button onClick={() => planner.unpin(start, entry.product_id)}>Release</button>
            : <button onClick={() => planner.pin(start, entry.product_id, entry.discount)}>Keep</button>}
          <button onClick={() => planner.ban(start, entry.product_id)}>Remove</button>
          {weeks.length > 1 && (
            <select value="" aria-label={`Move ${entry.name} to another week`}
              onChange={(e) => planner.move(start, e.target.value, entry.product_id, entry.discount)}>
              <option value="" disabled>Move to week…</option>
              {weeks.filter((w) => w !== start).map((w) => <option key={w} value={w}>{weekRange(w)}</option>)}
            </select>
          )}
        </footer>
      )}
    </article>
  );
}

export function Board({ week, weeks, barcodes, planner }: Props) {
  const [search, setSearch] = useState("");
  const [category, setCategory] = useState("");
  const [sort, setSort] = useState<keyof typeof SORTS>("score");
  const start = week.week_start;
  const items = inFlyer(week);
  const others = week.entries.filter((e) => !IN_FLYER.includes(e.status));
  const categories = [...new Set(others.map((e) => e.category))].sort();
  const shelf = others
    .filter((e) => (!category || e.category === category) && e.name.toLowerCase().includes(search.trim().toLowerCase()))
    .sort(SORTS[sort].by);

  return (
    <div className="board">
      <div className="folder" aria-label="This week's flyer"
        {...dropZone(true, (item) => { if (item.from === "shelf") planner.pin(start, item.product, item.discount); })}>
        <div className="folder-band"><strong>Flyer {weekRange(start)}</strong><span>{items.length} offers</span></div>
        {items.length === 0 && <p className="state">Nothing in this flyer. Drag a product here, or press + on the shelf.</p>}
        <div className="plan-grid">
          {items.map((e) => <Offer key={e.product_id} entry={e} week={week} weeks={weeks} barcodes={barcodes} planner={planner} />)}
        </div>
      </div>

      <aside className="shelf" aria-label="Products not in this flyer"
        {...dropZone(true, (item) => { if (item.from === "flyer") planner.ban(item.week, item.product); })}>
        <h3>Product shelf</h3>
        <p className="muted small">Drag into the flyer. Drop an offer here to take it out.</p>
        <input type="text" value={search} onChange={(e) => setSearch(e.target.value)} placeholder="Find a product" aria-label="Find a product" />
        <div className="shelf-filters">
          <select value={category} onChange={(e) => setCategory(e.target.value)} aria-label="Category">
            <option value="">All categories</option>
            {categories.map((c) => <option key={c}>{c}</option>)}
          </select>
          <select value={sort} onChange={(e) => setSort(e.target.value as keyof typeof SORTS)} aria-label="Sort the shelf">
            {Object.entries(SORTS).map(([key, s]) => <option key={key} value={key}>{s.label}</option>)}
          </select>
        </div>
        <ul>
          {shelf.map((e) => (
            <li key={e.product_id} draggable
              onDragStart={(ev) => startDrag(ev, { product: e.product_id, discount: e.discount, from: "shelf", week: start })}>
              <Photo entry={e} barcodes={barcodes} />
              <div>
                <strong>{e.name}</strong>
                <small>{e.reason || "Not needed"}</small>
                <small>
                  {pct(e.discount)} off: {eur(e.extra_revenue)} revenue, <span className={e.net_margin >= 0 ? "good" : "bad"}>{eur(e.net_margin)}</span> margin
                </small>
              </div>
              <button type="button" aria-label={`Add ${e.name} to the flyer`} onClick={() => planner.pin(start, e.product_id, e.discount)}>+</button>
            </li>
          ))}
          {shelf.length === 0 && <li className="state">No product matches.</li>}
        </ul>
      </aside>
    </div>
  );
}
