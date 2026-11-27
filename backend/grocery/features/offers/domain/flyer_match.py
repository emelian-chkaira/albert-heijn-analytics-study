"""Order the weekly flyer for each customer (pure numpy / pandas).

Everyone receives the same flyer, but the folder is only useful when the items
a customer cares about come first. The match of a customer with a flyer item is
the hand-weighted affinity (own history, similar products, segment), which also
works for items the customer never bought.
"""

import numpy as np
import pandas as pd

from grocery.features.offers.domain.affinity import affinity_signals, blend
from grocery.features.offers.domain.history import purchase_history

PICKS_PER_CUSTOMER = 6


def rank_flyer(
    transactions: pd.DataFrame,
    customer_ids: np.ndarray,
    product_ids: np.ndarray,
    segment_of: np.ndarray,
    flyer: pd.DataFrame,  # product_id, discount, offer_price
) -> pd.DataFrame:
    """One row per customer and flyer item: ``rank`` 1 = the best fit for that customer."""
    hist = purchase_history(transactions, customer_ids, product_ids)
    score = blend(affinity_signals(hist, segment_of))
    columns = np.searchsorted(product_ids, flyer["product_id"].to_numpy())
    match = score[:, columns]  # (customers, flyer items)
    order = np.argsort(-match, axis=1)[:, :PICKS_PER_CUSTOMER]

    rows = []
    for ci, customer_id in enumerate(customer_ids):
        for rank, item in enumerate(order[ci], start=1):
            rows.append(
                {
                    "customer_id": int(customer_id),
                    "rank": rank,
                    "product_id": int(flyer["product_id"].iloc[item]),
                    "discount": float(flyer["discount"].iloc[item]),
                    "offer_price": float(flyer["offer_price"].iloc[item]),
                    "match": round(float(match[ci, item]), 4),
                }
            )
    return pd.DataFrame(rows)
