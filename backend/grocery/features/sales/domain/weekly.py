"""Turn receipt lines into weekly sales per store and product."""

import numpy as np
import pandas as pd


def weekly_sales(
    transactions: pd.DataFrame,
    store_ids: pd.Series,
    product_ids: pd.Series,
    promo_calendar: pd.DataFrame,
) -> pd.DataFrame:
    """Units and revenue per store, product and week, as a complete grid.

    A week with no sale is present with 0 units. A forecasting model must see
    the zeros, otherwise it only learns from the weeks in which something sold.
    """
    agg = (
        transactions.assign(revenue=transactions["quantity"] * transactions["unit_price"])
        .groupby(["store_id", "product_id", "week_start"], as_index=False)
        .agg(units=("quantity", "sum"), revenue=("revenue", "sum"))
    )
    grid = pd.MultiIndex.from_product(
        [store_ids, product_ids, np.sort(transactions["week_start"].unique())],
        names=["store_id", "product_id", "week_start"],
    ).to_frame(index=False)
    out = grid.merge(agg, how="left", on=["store_id", "product_id", "week_start"])
    out = out.merge(promo_calendar, how="left", on=["product_id", "week_start"])
    out[["units", "revenue", "discount"]] = out[["units", "revenue", "discount"]].fillna(0)
    out["units"] = out["units"].astype(int)
    out["revenue"] = out["revenue"].round(2)
    return out
