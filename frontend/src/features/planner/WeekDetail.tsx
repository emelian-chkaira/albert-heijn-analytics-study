// One drafted flyer: its items, what else could go in, and what to order.

import { useState } from "react";

import { eur, eurCents, num, pct, shortDate } from "../../shared/lib/format";
import { Overlay } from "../../shared/ui/Overlay";
import { ProductImage, type Product } from "../catalog";
import { dealLabel, picture, weekRange } from "../flyer";
import type { Entry, Week } from "./api";
import { Publish } from "./Publish";
import type { PlannerSettings } from "./useSettings";

const IN_FLYER = ["picked", "pinned", "planned"];
const STATUS_LABEL = { picked: "Suggested", pinned: "Your choice", planned: "On calendar", available: "Available", blocked: "Left out" };

export const inFlyer = (week: Week) => week.entries.filter((e) => IN_FLYER.includes(e.status));

function ItemCard({ entry, week, barcode, planner }: {
  entry: Entry; week: string; barcode: string; planner: PlannerSettings;
}) {
  const fixed = entry.status === "planned";
  return (
    <article className={`plan-card ${entry.status}`}>
      <div className="plan-photo"><ProductImage barcode={barcode} fallback={picture(entry.name)} /></div>
      <header>
        <h4>{entry.name}</h4>
        <span className={`tag ${entry.status}`}>{STATUS_LABEL[entry.status]}</span>
      </header>
      <p className="plan-price">
        <strong>{eurCents(entry.offer_price)}</strong> <s>{eurCents(entry.base_price)}</s>
        <em>{dealLabel(entry.base_price, entry.offer_price, entry.discount)}</em>
      </p>
      <div className="depth" role="group" aria-label={`Discount for ${entry.name}`}>
        {entry.ladder.map((step) => (
          <button
            key={step.discount} disabled={fixed || !step.allowed}
            className={Math.abs(step.discount - entry.discount) < 0.001 ? "on" : ""}
            title={`${num(step.units)} units, net margin ${eur(step.net_margin)}`}
            onClick={() => planner.pin(week, entry.product_id, step.discount)}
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
            ? <button onClick={() => planner.unpin(week, entry.product_id)}>Release</button>
            : <button onClick={() => planner.pin(week, entry.product_id, entry.discount)}>Keep</button>}
          <button onClick={() => planner.ban(week, entry.product_id)}>Remove</button>
        </footer>
      )}
    </article>
  );
}

export function WeekDetail({ week, products, planner, next }: {
  week: Week; products: Product[]; planner: PlannerSettings; next: boolean;   // next: the only publishable week
}) {
  const [search, setSearch] = useState("");
  const [preview, setPreview] = useState(false);
  const barcodes = new Map(products.map((p) => [p.id, p.barcode]));
  const items = inFlyer(week);
  const recent = items.filter((e) => e.recent_promo).length;
  const others = week.entries.filter(
    (e) => !IN_FLYER.includes(e.status) && `${e.name} ${e.category}`.toLowerCase().includes(search.trim().toLowerCase()),
  );

  return (
    <>
      <section className="card">
        <div className="row-between wrap">
          <h2>Flyer of {weekRange(week.week_start)}</h2>
          <button className="primary" onClick={() => setPreview(true)}>Preview as shopper</button>
        </div>
        {next && <Publish planner={planner} />}
        {week.warnings.map((w) => <p key={w} className="notice">{w}</p>)}
        {recent > 0 && (
          <p className="notice">
            Price rule check: {recent} of {items.length} offers were also promoted in the 30 days before. Dutch rules say a
            crossed-out price must be the lowest price of those days (with exceptions, for example for perishables). To avoid
            this, set "Weeks before a product returns" to 5 or more.
          </p>
        )}
        <div className="plan-grid">
          {items.map((e) => (
            <ItemCard key={e.product_id} entry={e} week={week.week_start} barcode={barcodes.get(e.product_id) ?? ""} planner={planner} />
          ))}
        </div>
      </section>

      <section className="card">
        <div className="row-between wrap">
          <h2>Everything else</h2>
          <input type="text" value={search} onChange={(e) => setSearch(e.target.value)} placeholder="Find a product" aria-label="Find a product" />
        </div>
        <p className="hint">Best score first. "Add" puts a product in this week even when a rule said no.</p>
        <div className="table-wrap tall">
          <table className="compact-cells">
            <thead><tr><th>Product</th><th>Why not in the flyer</th><th className="right">Discount</th><th className="right">Extra revenue</th><th className="right">Net margin</th><th /></tr></thead>
            <tbody>
              {others.map((e) => (
                <tr key={e.product_id}>
                  <td>{e.name}{e.events.length > 0 && <span className="tag event">{e.events[0]}</span>}</td>
                  <td>{e.reason || "Not needed"}</td>
                  <td className="right">{pct(e.discount)}</td>
                  <td className="right">{eur(e.extra_revenue)}</td>
                  <td className={`right ${e.net_margin >= 0 ? "good" : "bad"}`}>{eur(e.net_margin)}</td>
                  <td className="right"><button onClick={() => planner.pin(week.week_start, e.product_id, e.discount)}>Add</button></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      <section className="card">
        <h2>What to order</h2>
        <p className="hint">High-case demand (90th percentile) of all branches. Stock is only known for the first week.</p>
        <div className="table-wrap">
          <table className="compact-cells">
            <thead><tr><th>Product</th><th className="right">Expected units</th><th className="right">High case</th><th className="right">Stock today</th><th className="right">Order by</th></tr></thead>
            <tbody>
              {items.map((e) => (
                <tr key={e.product_id}>
                  <td>{e.name}</td>
                  <td className="right">{num(e.units)}</td>
                  <td className="right">{num(e.high_units)}</td>
                  <td className="right">{e.stock_on_hand === null ? "–" : num(e.stock_on_hand)}</td>
                  <td className={`right ${e.order_late ? "bad" : ""}`}>{shortDate(e.order_by)}{e.order_late ? " (passed)" : ""}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      {preview && (
        <Overlay label="Shopper preview" wide onClose={() => setPreview(false)}>
          <h2>Draft flyer, {weekRange(week.week_start)}</h2>
          <p className="muted small">A preview of your draft. The published Weekly flyer page does not change.</p>
          <div className="preview-grid">
            {items.map((e) => (
              <div key={e.product_id}>
                <div className="plan-photo"><ProductImage barcode={barcodes.get(e.product_id) ?? ""} fallback={picture(e.name)} /></div>
                <em>{dealLabel(e.base_price, e.offer_price, e.discount)}</em>
                <strong>{e.name}</strong>
                <p><b>{eurCents(e.offer_price)}</b> <s>{eurCents(e.base_price)}</s></p>
              </div>
            ))}
          </div>
        </Overlay>
      )}
    </>
  );
}
