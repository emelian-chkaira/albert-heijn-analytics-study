"""Describe every customer with numbers computed from their receipts (pure pandas)."""

import numpy as np
import pandas as pd


def customer_behaviour(transactions: pd.DataFrame, products: pd.DataFrame) -> pd.DataFrame:
    """One row per customer: how often, how much, what and when they buy."""
    tx = transactions.merge(
        products[["id", "category", "tier"]], left_on="product_id", right_on="id"
    )
    tx["spend"] = tx["quantity"] * tx["unit_price"]
    tx["weekend"] = tx["date"].dt.day_of_week >= 5
    last_week = tx["week_start"].max()

    # A visit = one customer on one day.
    visits = tx.groupby(["customer_id", "date"]).agg(
        value=("spend", "sum"), items=("quantity", "sum"), weekend=("weekend", "first")
    )
    out = visits.groupby("customer_id").agg(
        n_visits=("value", "size"),
        avg_basket_value=("value", "mean"),
        avg_items=("items", "mean"),
        weekend_share=("weekend", "mean"),
        total_spend=("value", "sum"),
    )
    span = tx.groupby("customer_id")["week_start"].agg(first="min", last="max")
    weeks_active = (span["last"] - span["first"]).dt.days // 7 + 1
    out["visits_per_week"] = out["n_visits"] / weeks_active
    out["weekly_spend"] = out["total_spend"] / weeks_active
    out["recency_weeks"] = (last_week - span["last"]).dt.days // 7

    spend = tx.groupby("customer_id")["spend"].sum()
    out["promo_share"] = tx[tx["on_promo"]].groupby("customer_id")["spend"].sum() / spend
    out["premium_share"] = tx[tx["tier"] == "premium"].groupby("customer_id")["spend"].sum() / spend
    shares = tx.pivot_table(
        index="customer_id", columns="category", values="spend", aggfunc="sum", fill_value=0
    )
    shares = shares.div(shares.sum(axis=1), axis=0).add_prefix("cat_")

    out = out.join(shares).fillna(0.0)
    # Basket value and size are skewed (a few very large baskets); the logarithm tames them.
    out["log_basket_value"] = np.log1p(out["avg_basket_value"])
    out["log_items"] = np.log1p(out["avg_items"])
    return out.drop(columns=["n_visits", "total_spend"]).reset_index()


def clustering_columns(behaviour: pd.DataFrame) -> list[str]:
    """The measures used to compare customers."""
    base = ["log_basket_value", "log_items", "visits_per_week", "promo_share", "premium_share",
            "weekend_share"]  # fmt: skip
    return base + sorted(c for c in behaviour.columns if c.startswith("cat_"))
