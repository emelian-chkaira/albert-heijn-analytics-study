"""What past promotions really did, measured from weekly sales.

Baseline = average units of the same product in the weeks without a promotion, up
to six weeks before and after. Against it:

  uplift          units in the promotion week
  dip             units in the week after (stock bought early shows up here)
  cannibalisation units of the OTHER, unpromoted products of the category that week
"""

import numpy as np
import pandas as pd

WINDOW = 6


def measure(sales: pd.DataFrame) -> pd.DataFrame:
    """``sales``: week_start, product_id, units, discount (chain totals, one row each)."""
    sales = sales.sort_values(["product_id", "week_start"]).reset_index(drop=True)
    baseline = np.full(len(sales), np.nan)
    for _, group in sales.groupby("product_id", sort=False):
        units = group["units"].to_numpy(float)
        quiet = group["discount"].to_numpy() == 0
        for position, row in enumerate(group.index):
            low, high = max(0, position - WINDOW), min(len(group), position + WINDOW + 1)
            near = quiet[low:high].copy()
            near[position - low] = False
            if near.sum() >= 3:
                baseline[row] = units[low:high][near].mean()
    sales["baseline"] = baseline
    return sales


def past_promotions(sales: pd.DataFrame, products: pd.DataFrame) -> pd.DataFrame:
    """One row per promotion week of a product, with its measured effects."""
    info = products.rename(columns={"id": "product_id"})[
        ["product_id", "name", "category", "base_price", "unit_cost"]
    ]
    data = measure(sales).merge(info, on="product_id")
    data = data.sort_values(["product_id", "week_start"]).reset_index(drop=True)
    by_product = data.groupby("product_id", sort=False)
    next_quiet = by_product["discount"].shift(-1) == 0
    data["dip"] = (
        by_product["units"].shift(-1) / by_product["baseline"].shift(-1) - 1
    ).where(next_quiet)

    quiet = data[(data["discount"] == 0) & data["baseline"].notna()]
    others = quiet.groupby(["week_start", "category"])[["units", "baseline"]].sum()
    others = (others["units"] / others["baseline"] - 1).rename("cannibalisation").reset_index()

    promos = data[(data["discount"] > 0) & (data["baseline"] > 0)].merge(
        others, on=["week_start", "category"], how="left"
    )
    price, cost = promos["base_price"], promos["unit_cost"]
    promos["uplift"] = promos["units"] / promos["baseline"] - 1
    promos["margin_effect"] = promos["units"] * (
        price * (1 - promos["discount"]) - cost
    ) - promos["baseline"] * (price - cost)
    promos["revenue_effect"] = (
        promos["units"] * price * (1 - promos["discount"]) - promos["baseline"] * price
    )
    return promos


def _summary(promos: pd.DataFrame, by: str) -> list[dict]:
    out = promos.groupby(by).agg(
        promotions=("uplift", "size"),
        uplift=("uplift", "median"),
        margin_effect=("margin_effect", "mean"),
        revenue_effect=("revenue_effect", "mean"),
    )
    return out.reset_index().to_dict("records")


def review(promos: pd.DataFrame) -> dict:
    def middle(column: str) -> float:
        values = promos[column].dropna()
        return float(values.median()) if len(values) else 0.0

    per_product = (
        promos.groupby(["name", "category"])
        .agg(promotions=("uplift", "size"), uplift=("uplift", "median"),
             margin_effect=("margin_effect", "sum"))
        .reset_index()
        .sort_values("margin_effect", ascending=False)
    )
    month = promos.assign(month=pd.to_datetime(promos["week_start"]).dt.strftime("%Y-%m"))
    return {
        "promotions": int(len(promos)),
        "paid_off_share": float((promos["margin_effect"] > 0).mean()) if len(promos) else 0.0,
        "uplift": middle("uplift"),
        "dip": middle("dip"),
        "cannibalisation": middle("cannibalisation"),
        "margin_effect": float(promos["margin_effect"].sum()),
        "revenue_effect": float(promos["revenue_effect"].sum()),
        "by_discount": _summary(promos, "discount"),
        "by_category": _summary(promos, "category"),
        "by_month": _summary(month, "month"),
        "best": per_product.head(8).to_dict("records"),
        "worst": per_product.tail(8).iloc[::-1].to_dict("records"),
    }
