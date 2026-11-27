"""Business rules that turn affinity scores into offers.

Three offer types, each with a different goal:

  * cross_sell        a product that is not in the customer's basket today but
                      that they probably like (grows the basket);
  * lapsed_favourite  a product they used to buy regularly and stopped
                      (wins the product back);
  * win_back          the customer has not visited for 3+ weeks: their number
                      one product with a deeper discount (wins the customer back).

Guard rails that connect offers to the rest of the business:
  * never promote a product the forecast says will run out in the customer's store;
  * prefer products the store has too much of;
  * skip products already on a chain-wide promotion next week, including the flyer;
  * never discount below cost plus 5%.
"""

import numpy as np
import pandas as pd

from grocery.features.offers.domain.affinity import affinity_signals, blend
from grocery.features.offers.domain.history import RECENT_WEEKS, purchase_history

MAX_OFFERS = 3
MAX_PER_TYPE = 2
WIN_BACK_AFTER_WEEKS = 3
MIN_MARGIN = 1.05  # offer price must be at least cost x 1.05
OVERSTOCK_BOOST = 1.2


def discount_tiers(promo_share: pd.Series) -> np.ndarray:
    """10 / 15 / 20% by how much of their spend a customer makes on promotion.

    The more someone buys on promotion, the more discount it takes to change
    what they do.
    """
    low, high = promo_share.quantile([1 / 3, 2 / 3])
    return np.select([promo_share <= low, promo_share <= high], [0.10, 0.15], default=0.20)


def build_offers(
    transactions: pd.DataFrame,
    products: pd.DataFrame,
    customers: pd.DataFrame,  # customer_id, segment_id, promo_share, recency_weeks
    segment_names: pd.Series,  # segment id -> name
    home_store: pd.Series,  # customer id -> store id
    promo_calendar: pd.DataFrame,
    stock_status: dict[tuple[int, int], str],  # (store id, product id) -> status
    propensity: np.ndarray | None = None,  # (customers, products) purchase probability
    flyer_products: frozenset[int] = frozenset(),  # products in next week's flyer
) -> pd.DataFrame:
    """One row per offer; ``rank`` 1 is the best offer for that customer.

    Cross-sell candidates are ordered by ``propensity`` (the learned model) when
    given, otherwise by the hand-weighted blend of the three affinity signals.
    """
    customer_ids = np.sort(customers["customer_id"].to_numpy())
    product_ids = np.sort(products["id"].to_numpy())
    table = customers.set_index("customer_id").loc[customer_ids]
    prod = products.set_index("id").loc[product_ids]
    segment_of = table["segment_id"].to_numpy()

    hist = purchase_history(transactions, customer_ids, product_ids)
    signals = affinity_signals(hist, segment_of)
    z, corr = signals["_z"], signals["_corr"]
    if propensity is None:
        score = blend(signals)
    else:
        # Rescale each customer's probabilities to 0..1 so that cross-sell scores
        # stay comparable with the lapsed-favourite and win-back scores.
        score = propensity / (propensity.max(axis=1, keepdims=True) + 1e-9)
    base_discount = discount_tiers(table["promo_share"])

    next_week = transactions["week_start"].max() + pd.Timedelta(weeks=1)
    on_promo_next = set(promo_calendar.loc[promo_calendar["week_start"] == next_week, "product_id"])
    on_promo_next |= set(flyer_products)  # the flyer already gives everyone that discount

    names = prod["name"].to_numpy()
    price = prod["base_price"].to_numpy()
    cost = prod["unit_cost"].to_numpy()
    recency = table["recency_weeks"].to_numpy()
    weeks_since = np.where(hist.last_week >= 0, hist.cutoff - hist.last_week, 0)
    span = np.maximum(hist.last_week - hist.first_week, 1)
    interval = span / np.maximum(hist.weeks_bought - 1, 1)  # usual weeks between purchases
    habit = np.clip(hist.weeks_bought / (span + 1), 0, 1)  # how regular the purchase was

    offers = []
    for ci, customer_id in enumerate(customer_ids):
        store = int(home_store.loc[customer_id])
        candidates = []  # (score, type, product index, discount, reason)

        if recency[ci] >= WIN_BACK_AFTER_WEEKS:
            favourite = int(hist.weeks_bought[ci].argmax())
            candidates.append(
                (2.0, "win_back", favourite, base_discount[ci] + 0.05,
                 f"No visit for {recency[ci]} weeks. {names[favourite]} is their "
                 "most-bought product.")
            )  # fmt: skip

        lapsed = np.nonzero(
            (hist.weeks_bought[ci] >= 5)
            & (weeks_since[ci] >= np.maximum(4, 3 * interval[ci]))
            & (weeks_since[ci] > recency[ci] + 2)  # the product lapsed, not the whole customer
        )[0]
        for pi in lapsed:
            candidates.append(
                (0.5 + 0.5 * habit[ci, pi], "lapsed_favourite", int(pi), base_discount[ci],
                 f"Bought in {int(hist.weeks_bought[ci, pi])} different weeks, "
                 f"but not in the last {int(weeks_since[ci, pi])} weeks.")
            )  # fmt: skip

        new = np.nonzero(hist.recent_weeks_bought[ci] == 0)[0]
        for pi in new[np.argsort(-score[ci, new])][:6]:
            because = names[int((z[ci] * corr[:, pi]).argmax())]
            if hist.weeks_bought[ci, pi] > 0:
                why = (
                    f"Bought {int(hist.weeks_bought[ci, pi])} time(s) before, none in the "
                    f"last {RECENT_WEEKS} weeks; goes with {because}, which they buy a lot."
                )
            else:
                why = (
                    f"New for this customer. Liked by {segment_names[segment_of[ci]]} "
                    f"and by people who buy {because}."
                )
            if propensity is not None:
                why += f" The model gives it a {propensity[ci, pi]:.0%} chance in the next 4 weeks."
            candidates.append((float(score[ci, pi]), "cross_sell", int(pi), base_discount[ci], why))

        allowed = []
        for s, kind, pi, discount, reason in candidates:
            product_id = int(product_ids[pi])
            status = stock_status.get((store, product_id), "ok")
            if status == "stockout_risk" or product_id in on_promo_next:
                continue
            if status == "overstock":
                s, reason = s * OVERSTOCK_BOOST, reason + " The store has surplus stock."
            # Margin guard: lower the discount until the offer price covers cost + 5%.
            while discount > 0.05 and price[pi] * (1 - discount) < cost[pi] * MIN_MARGIN:
                discount -= 0.05
            allowed.append((s, kind, pi, round(float(discount), 2), reason))
        allowed.sort(key=lambda x: -x[0])

        rank, per_type, seen = 0, {}, set()
        for s, kind, pi, discount, reason in allowed:
            if pi in seen or per_type.get(kind, 0) >= MAX_PER_TYPE or rank >= MAX_OFFERS:
                continue
            seen.add(pi)
            per_type[kind] = per_type.get(kind, 0) + 1
            rank += 1
            offers.append(
                {
                    "customer_id": int(customer_id),
                    "rank": rank,
                    "product_id": int(product_ids[pi]),
                    "offer_type": kind,
                    "discount": discount,
                    "offer_price": round(float(price[pi] * (1 - discount)), 2),
                    "score": round(float(s), 4),
                    "reason": reason,
                }
            )
    return pd.DataFrame(offers)
