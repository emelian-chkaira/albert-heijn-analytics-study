// "Your deals": what the offer model picked for one (simulated) shopper.

import { useCustomer, useCustomers, type OfferType } from "../../customers";
import type { Product, Store } from "../../catalog";
import { type Deal, toDeal } from "../deals";
import type { ShoppingList } from "../useShoppingList";
import { BonusCard } from "./BonusCard";
import { DealCard } from "./DealCard";
import type { Shopper } from "./useShopper";

// A shopper gets a friendly reason; the model's full reasoning stays in the planner pages.
const WHY: Record<OfferType, string> = {
  cross_sell: "Goes well with what you buy",
  lapsed_favourite: "A favourite you have not bought lately",
  win_back: "Nice to have you back",
};

export function PersonalDeals({ deals, products, store, list, shopper, onOpen }: {
  deals: Deal[]; products: Product[]; store: Store; list: ShoppingList; shopper: Shopper;
  onOpen: (deal: Deal) => void;
}) {
  const sample = useCustomers({ limit: 8, offset: 0 });
  const customerId = shopper.customerId ?? sample.data?.items[0]?.id;
  const customer = useCustomer(customerId);
  const find = (name: string) => products.find((p) => p.name === name);

  const personal = (customer.data?.offers ?? []).slice(0, 4).flatMap((offer) => {
    const product = products.find((p) => p.id === offer.product_id);
    // Offers never double a flyer product (a published draft can add one after offers were made).
    return product && !deals.some((d) => d.id === product.id)
      ? [{ offer, deal: toDeal(product, offer.offer_price, offer.discount) }] : [];
  });
  const fromFlyer = (customer.data?.flyer ?? []).slice(0, 4).flatMap((pick) => deals.filter((d) => d.name === pick.product));
  // What they buy most often; this week's price when the product happens to be on offer.
  const again = (customer.data?.top_products ?? []).slice(0, 4).flatMap((top) => {
    const product = find(top.product);
    return product ? [{ weeks: top.weeks_bought, deal: deals.find((d) => d.id === product.id) ?? toDeal(product) }] : [];
  });

  return (
    <section className="personal" id="your-deals">
      <div className="row-between wrap">
        <h2>Your deals</h2>
        <label className="field inline">
          <span>Preview as shopper</span>
          <select value={customerId ?? ""} onChange={(e) => shopper.setCustomerId(Number(e.target.value))}>
            {sample.data?.items.map((c) => <option key={c.id} value={c.id}>#{c.id} · {c.segment}</option>)}
          </select>
        </label>
      </div>
      {(sample.isError || customer.isError) && <p className="state error">Could not load your deals.</p>}
      {customer.isPending && !customer.isError && <p className="state">Loading your deals…</p>}
      {customer.data && (
        <>
          <BonusCard customerId={customer.data.id} segment={customer.data.segment} branch={store.city} />

          <h3 className="sub">Your personal box: activate to use the price</h3>
          <div className="deal-grid">
            {personal.map(({ offer, deal }) => {
              const key = `${customer.data.id}-${deal.id}`;
              return (
                <DealCard
                  key={deal.id} deal={deal} list={list} onOpen={onOpen} note={WHY[offer.offer_type]}
                  action={shopper.isActive(key) ? undefined : (
                    <button className="activate" onClick={() => shopper.activate(key)}>Activate</button>
                  )}
                />
              );
            })}
          </div>

          <h3 className="sub">From this flyer, picked for you</h3>
          <div className="deal-grid">
            {fromFlyer.map((deal) => <DealCard key={deal.id} deal={deal} list={list} onOpen={onOpen} />)}
          </div>

          <h3 className="sub">Buy again</h3>
          <div className="deal-grid">
            {again.map(({ weeks, deal }) => (
              <DealCard key={deal.id} deal={deal} list={list} onOpen={onOpen} note={`Bought in ${weeks} weeks`} />
            ))}
          </div>
        </>
      )}
    </section>
  );
}
