// One drafted flyer: arrange it, check it, preview it, and see what to order.

import { type ReactNode, useState } from "react";

import { eur, eurCents, num, shortDate } from "../../shared/lib/format";
import { Overlay } from "../../shared/ui/Overlay";
import { ProductImage, type Product } from "../catalog";
import { dealLabel, picture, weekRange } from "../flyer";
import type { Week } from "./api";
import { Board, inFlyer } from "./Board";
import { Publish } from "./Publish";
import type { PlannerSettings } from "./useSettings";

function Check({ ok, title, children }: { ok: boolean; title: string; children: ReactNode }) {
  return (
    <li className={ok ? "ok" : "attention"}>
      <b aria-hidden="true">{ok ? "✓" : "!"}</b>
      <div><strong>{title}</strong><p>{children}</p></div>
    </li>
  );
}

export function WeekDetail({ week, weeks, products, planner, budget, next }: {
  week: Week; weeks: string[]; products: Product[]; planner: PlannerSettings; budget: number;
  next: boolean;   // the only publishable week
}) {
  const [preview, setPreview] = useState(false);
  const barcodes = new Map(products.map((p) => [p.id, p.barcode]));
  const items = inFlyer(week);
  const recent = items.filter((e) => e.recent_promo).length;
  const late = items.filter((e) => e.order_late && e.status !== "planned").length;
  const short = items.filter((e) => e.stockout_share >= 0.2).length;
  const given = Math.max(-week.totals.own_margin, 0);

  return (
    <>
      <header className="step-head">
        <b>2</b>
        <div><h2>Arrange the flyer of {weekRange(week.week_start)}</h2><p className="hint">Change a discount, drag offers in and out, or drop one on another week above. A product you add takes the place of the weakest suggestion; one you remove is replaced by the next best.</p></div>
        <button className="primary" onClick={() => setPreview(true)}>Preview as shopper</button>
      </header>
      <Board week={week} weeks={weeks} barcodes={barcodes} planner={planner} />

      <header className="step-head">
        <b>3</b>
        <div><h2>Is it ready?</h2><p className="hint">Four things to check before it goes to print.</p></div>
      </header>
      <ul className="checks-list">
        <Check ok={given <= budget + 0.5} title="Budget">
          Your picks give up {eur(given)} of margin; the budget is {eur(budget)}.
        </Check>
        <Check ok={recent === 0} title="Price rule">
          {recent === 0
            ? "No offer was promoted in the 30 days before."
            : <>{recent} of {items.length} offers were also promoted in the 30 days before. Dutch rules say a crossed-out price
              must be the lowest of those days (perishables are one exception). Set "Weeks before a product returns" to 5 or more.</>}
        </Check>
        <Check ok={late === 0} title="Order dates">
          {late === 0 ? "Everything can still be ordered in time." : `${late} offers are past their order date: the lead time is too long now.`}
        </Check>
        <Check ok={short === 0} title="Stock">
          {short === 0 ? "No offer is flagged as likely to run out." : `${short} offers may run out in some branches. Order the high case.`}
        </Check>
      </ul>
      {week.warnings.map((w) => <p key={w} className="notice">{w}</p>)}

      <section className="card">
        <h2>What to order</h2>
        <p className="hint">High-case demand (90th percentile) of all branches. Stock is only known for the first week.</p>
        <div className="table-wrap tall">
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

      {next && (
        <>
          <header className="step-head">
            <b>4</b>
            <div><h2>Show it to shoppers</h2><p className="hint">Only next week's flyer can be published.</p></div>
          </header>
          <Publish planner={planner} />
        </>
      )}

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
