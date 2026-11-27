"""Turn receipt lines into customer x product purchase matrices (pure numpy)."""

from dataclasses import dataclass

import numpy as np
import pandas as pd

RECENT_WEEKS = 26  # "does not buy it today" = not bought in the last 26 weeks


@dataclass(frozen=True)
class PurchaseHistory:
    customer_ids: np.ndarray
    product_ids: np.ndarray
    weeks_bought: np.ndarray  # (customers, products): number of weeks with a purchase
    recent_weeks_bought: np.ndarray  # same, last RECENT_WEEKS only
    first_week: np.ndarray  # week index of the first purchase (-1 = never)
    last_week: np.ndarray  # week index of the last purchase (-1 = never)
    cutoff: int  # index of the last week included


def purchase_history(
    transactions: pd.DataFrame, customer_ids: np.ndarray, product_ids: np.ndarray
) -> PurchaseHistory:
    first = transactions["week_start"].min()
    lines = pd.DataFrame(
        {
            "c": np.searchsorted(customer_ids, transactions["customer_id"]),
            "p": np.searchsorted(product_ids, transactions["product_id"]),
            "w": ((transactions["week_start"] - first).dt.days // 7).to_numpy(),
        }
    ).drop_duplicates()
    cutoff = int(lines["w"].max())
    shape = (len(customer_ids), len(product_ids))
    c, p, w = lines["c"].to_numpy(), lines["p"].to_numpy(), lines["w"].to_numpy()

    weeks_bought = np.zeros(shape)
    np.add.at(weeks_bought, (c, p), 1)
    recent = np.zeros(shape)
    is_recent = w > cutoff - RECENT_WEEKS
    np.add.at(recent, (c[is_recent], p[is_recent]), 1)
    last_week = np.full(shape, -1)
    np.maximum.at(last_week, (c, p), w)
    first_week = np.full(shape, 10**6)
    np.minimum.at(first_week, (c, p), w)
    first_week[first_week == 10**6] = -1
    return PurchaseHistory(
        customer_ids, product_ids, weeks_bought, recent, first_week, last_week, cutoff
    )
