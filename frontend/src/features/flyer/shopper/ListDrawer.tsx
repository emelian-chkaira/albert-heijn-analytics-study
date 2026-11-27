// The shopping list and a practice pick-up order. No personal or payment details are asked
// for and nothing leaves the browser.

import { useState } from "react";

import { eurCents } from "../../../shared/lib/format";
import { ProductImage, type Store } from "../../catalog";
import { picture, pickupDays } from "../deals";
import type { ShoppingList } from "../useShoppingList";
import { AddButton } from "./Controls";
import { Overlay } from "../../../shared/ui/Overlay";
import type { PracticeOrder, Shopper } from "./useShopper";

const TIMES = ["09:00 – 11:00", "12:00 – 14:00", "17:00 – 19:00", "19:00 – 21:00"];

export function ListDrawer({ list, shopper, store, weekStart, onClose }: {
  list: ShoppingList; shopper: Shopper; store: Store; weekStart: string; onClose: () => void;
}) {
  const days = pickupDays(weekStart);
  const [step, setStep] = useState<"list" | "pickup" | "done">("list");
  const [day, setDay] = useState(days[0]);
  const [time, setTime] = useState(TIMES[2]);
  const [placed, setPlaced] = useState<PracticeOrder>();

  const place = () => {
    const order: PracticeOrder = {
      code: `GI-${Date.now().toString(36).slice(-5).toUpperCase()}`,
      store: store.name, slot: `${day}, ${time}`, items: list.items, total: list.total, saved: list.saved,
    };
    shopper.addOrder(order);
    setPlaced(order);
    list.clear();
    setStep("done");
  };

  return (
    <Overlay label="Your shopping list" side onClose={onClose}>
      {step === "list" && (
        <>
          <h2>Your shopping list</h2>
          {!list.lines.length && <p className="muted">Nothing yet. Press + on a product to add it.</p>}
          <ul className="plain list-lines">
            {list.lines.map((line) => (
              <li key={line.id}>
                <span className="thumb"><ProductImage barcode={line.barcode} fallback={picture(line.name)} /></span>
                <div>
                  <strong>{line.name}</strong>
                  <small>{line.size || "per item"} · {eurCents(line.price)} each</small>
                </div>
                <AddButton deal={line} list={list} />
                <b>{eurCents(line.count * line.price)}</b>
              </li>
            ))}
          </ul>
          {list.lines.length > 0 && (
            <>
              <div className="list-total">
                <span>Total</span><strong>{eurCents(list.total)}</strong>
                <span>You save</span><strong className="good">{eurCents(list.saved)}</strong>
              </div>
              <button className="cta" onClick={() => setStep("pickup")}>Plan a pick-up (practice)</button>
              <div className="row-between">
                <button onClick={list.clear}>Empty list</button>
                <button onClick={() => window.print()}>Print</button>
              </div>
            </>
          )}
          {shopper.orders.length > 0 && (
            <>
              <h3>Your practice orders</h3>
              <ul className="plain order-history">
                {shopper.orders.map((o) => (
                  <li key={o.code}><b>{o.code}</b> {o.slot} · {o.items} items · {eurCents(o.total)}<small>{o.store}</small></li>
                ))}
              </ul>
            </>
          )}
        </>
      )}

      {step === "pickup" && (
        <>
          <h2>Pick-up moment</h2>
          <p className="muted">{store.name}<br />{store.street}, {store.postcode} {store.city}</p>
          <fieldset className="choice"><legend>Day</legend>
            {days.map((d) => <button key={d} className={d === day ? "on" : ""} aria-pressed={d === day} onClick={() => setDay(d)}>{d}</button>)}
          </fieldset>
          <fieldset className="choice"><legend>Time</legend>
            {TIMES.map((t) => <button key={t} className={t === time ? "on" : ""} aria-pressed={t === time} onClick={() => setTime(t)}>{t}</button>)}
          </fieldset>
          <div className="list-total"><span>{list.items} items</span><strong>{eurCents(list.total)}</strong></div>
          <button className="cta" onClick={place}>Confirm practice order</button>
          <button onClick={() => setStep("list")}>Back to the list</button>
          <p className="muted small">A simulation: no account, no payment, and no shop receives anything.</p>
        </>
      )}

      {step === "done" && placed && (
        <div className="order-done">
          <span aria-hidden="true">✅</span>
          <h2>Practice order {placed.code}</h2>
          <p>{placed.slot}<br />{placed.store}</p>
          <p>{placed.items} items · {eurCents(placed.total)} · you would save {eurCents(placed.saved)}</p>
          <p className="muted small">Nothing was really ordered.</p>
          <button className="cta" onClick={onClose}>Done</button>
        </div>
      )}
    </Overlay>
  );
}
