"""Learning data for the purchase-propensity model (pure numpy / pandas).

The question the model answers: "this customer has not bought this product
lately; how likely are they to buy it in the next 4 weeks?"

A ``Window`` is one such question set, built at one point in time:

  * everything the model may know at that moment (purchases BEFORE the cut date)
    becomes the features of every (customer, product) pair;
  * what happened in the 4 weeks AFTER the cut date becomes the answer (label).

Cut at an old date and the answers are known, so the model can learn from them.
Cut at today and there are no answers: that window is scored to make offers.
Because windows are cut by date, the model never learns from the future.
"""

from dataclasses import dataclass

import numpy as np
import pandas as pd

from grocery.features.offers.domain.affinity import affinity_signals
from grocery.features.offers.domain.history import PurchaseHistory, purchase_history

LABEL_WEEKS = 4
BASKET_WEEKS = 4  # "what is in the basket lately" for the bought-together signal
NEVER = 200  # weeks-since-last-purchase of a product that was never bought

FEATURE_NAMES = [
    "own_history", "similar_products", "segment_popularity", "bought_together",
    "weeks_bought", "weeks_since_last", "habit", "category_share",
    "product_popularity", "price", "tier", "category",
    "customer_promo_share", "customer_recency", "customer_visits_per_week",
]  # fmt: skip


@dataclass(frozen=True)
class Window:
    cutoff_date: pd.Timestamp
    hist: PurchaseHistory
    signals: dict[str, np.ndarray]
    matrix: np.ndarray  # (customers * products, features), row = customer * P + product
    eligible: np.ndarray  # (customers, products): not bought in the last 26 weeks
    bought_after: np.ndarray | None  # (customers, products): bought in the next 4 weeks
    visited_after: np.ndarray | None  # (customers,): came back in the next 4 weeks


def bought_together(
    transactions: pd.DataFrame, recent: np.ndarray, product_ids: np.ndarray
) -> np.ndarray:
    """Market-basket signal: how often is each product bought in the same visit
    as the products in this customer's recent baskets?

    ``lift(a, b)`` = how many times more often a and b share a visit than
    chance alone would predict. 1 = unrelated, 3 = bought together 3x as often.
    A customer's score for product b is the average log-lift between b and
    everything in their last baskets.
    """
    visit = transactions.groupby(["customer_id", "date"]).ngroup().to_numpy()  # one id per visit
    column = np.searchsorted(product_ids, transactions["product_id"])
    baskets = np.zeros((visit.max() + 1, len(product_ids)), dtype=np.float32)
    baskets[visit, column] = 1
    together = baskets.T @ baskets
    count = np.diag(together).copy()
    lift = together * len(baskets) / (np.outer(count, count) + 1e-9)
    log_lift = np.log(np.clip(lift, 0.2, 5.0))
    np.fill_diagonal(log_lift, 0.0)
    return (recent @ log_lift) / np.maximum(recent.sum(axis=1, keepdims=True), 1)


def customer_context(before: pd.DataFrame, customer_ids: np.ndarray, cutoff: pd.Timestamp):
    """Promotion share, weeks since the last visit and visits per week, as of the cut date."""
    spend = before["quantity"] * before["unit_price"]
    by_customer = pd.DataFrame(
        {"customer_id": before["customer_id"], "spend": spend,
         "promo_spend": spend.where(before["on_promo"], 0.0)}
    ).groupby("customer_id").sum()  # fmt: skip
    promo = (by_customer["promo_spend"] / by_customer["spend"]).reindex(customer_ids).fillna(0)
    visits = before[["customer_id", "date"]].drop_duplicates().groupby("customer_id").size()
    last_week = before.groupby("customer_id")["week_start"].max()
    first_week = before.groupby("customer_id")["week_start"].min()
    active_weeks = ((cutoff - first_week).dt.days // 7 + 1).reindex(customer_ids)
    recency = ((cutoff - last_week).dt.days // 7).reindex(customer_ids).fillna(52)
    per_week = (visits.reindex(customer_ids) / active_weeks).fillna(0)
    return promo.to_numpy(), recency.to_numpy(), per_week.to_numpy()


def build_window(
    transactions: pd.DataFrame,
    customer_ids: np.ndarray,
    product_ids: np.ndarray,
    segment_of: np.ndarray,
    products: pd.DataFrame,  # indexed by product id: category, tier, base_price
    cutoff_date: pd.Timestamp | None = None,
) -> Window:
    """Features as of ``cutoff_date`` (default: all data), plus labels when a future exists."""
    if cutoff_date is None:
        before, after = transactions, None
        cutoff_date = transactions["week_start"].max()
    else:
        before = transactions[transactions["week_start"] <= cutoff_date]
        limit = cutoff_date + pd.Timedelta(weeks=LABEL_WEEKS)
        after = transactions[
            (transactions["week_start"] > cutoff_date) & (transactions["week_start"] <= limit)
        ]

    hist = purchase_history(before, customer_ids, product_ids)
    signals = affinity_signals(hist, segment_of)
    C, P = len(customer_ids), len(product_ids)

    basket_start = cutoff_date - pd.Timedelta(weeks=BASKET_WEEKS - 1)
    recent_lines = before[before["week_start"] >= basket_start]
    recent = np.zeros((C, P), dtype=np.float32)
    recent[
        np.searchsorted(customer_ids, recent_lines["customer_id"]),
        np.searchsorted(product_ids, recent_lines["product_id"]),
    ] = 1
    together = bought_together(before, recent, product_ids)

    weeks_since = np.where(hist.last_week >= 0, hist.cutoff - hist.last_week, NEVER)
    span = np.maximum(hist.last_week - hist.first_week, 1)
    habit = np.clip(hist.weeks_bought / (span + 1), 0, 1)
    category = pd.Categorical(products["category"]).codes
    same_category = (category[:, None] == category[None, :]).astype(float)
    category_share = (hist.weeks_bought @ same_category) / (
        hist.weeks_bought.sum(axis=1, keepdims=True) + 1e-9
    )
    popularity = np.broadcast_to((hist.recent_weeks_bought > 0).mean(axis=0), (C, P))
    tier = products["tier"].map({"value": 0, "standard": 1, "premium": 2}).to_numpy()
    promo, recency, per_week = customer_context(before, customer_ids, cutoff_date)

    def per_product(values):
        return np.broadcast_to(values, (C, P))

    def per_customer(values):
        return np.broadcast_to(values[:, None], (C, P))

    columns = [
        signals["own_history"], signals["similar_products"], signals["segment"], together,
        hist.weeks_bought, weeks_since, habit, category_share, popularity,
        per_product(products["base_price"].to_numpy()), per_product(tier),
        per_product(category), per_customer(promo), per_customer(recency),
        per_customer(per_week),
    ]  # fmt: skip
    matrix = np.stack([np.asarray(c, dtype=np.float32) for c in columns], axis=-1)

    bought_after = visited_after = None
    if after is not None:
        bought_after = np.zeros((C, P), dtype=bool)
        bought_after[
            np.searchsorted(customer_ids, after["customer_id"]),
            np.searchsorted(product_ids, after["product_id"]),
        ] = True
        visited_after = bought_after.any(axis=1)
    return Window(
        cutoff_date, hist, signals, matrix.reshape(C * P, -1),
        hist.recent_weeks_bought == 0, bought_after, visited_after,
    )  # fmt: skip


def training_arrays(windows: list[Window]) -> tuple[np.ndarray, np.ndarray]:
    """Stack labelled windows into one (features, bought) training set.

    Only customers who came back in the label period are used: for them "did not
    buy it" is a real answer, not just "did not come to the store".
    """
    features, labels = [], []
    for window in windows:
        keep = (window.eligible & window.visited_after[:, None]).ravel()
        features.append(window.matrix[keep])
        labels.append(window.bought_after.ravel()[keep])
    return np.concatenate(features), np.concatenate(labels)
