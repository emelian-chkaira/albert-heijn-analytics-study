"""Business rule: compare stock on hand with forecast demand."""

import numpy as np
import pandas as pd

STOCKOUT_BELOW_WEEKS = 2  # less cover than this: we will probably run out
OVERSTOCK_ABOVE_WEEKS = 6  # more cover than this: money is sitting on the shelf


def recent_weekly_demand(weekly: pd.DataFrame, weeks: int = 4) -> pd.DataFrame:
    cutoff = weekly["week_start"].max() - pd.Timedelta(weeks=weeks)
    recent = weekly[weekly["week_start"] > cutoff]
    return (
        recent.groupby(["store_id", "product_id"], as_index=False)["units"]
        .mean()
        .rename(columns={"units": "recent_weekly"})
    )


def assess_stock(forecast: pd.DataFrame, stock: pd.DataFrame) -> pd.DataFrame:
    """Weeks of cover = stock on hand / forecast weekly demand, then a status."""
    total = (
        forecast.groupby(["store_id", "product_id"], as_index=False)["p50"]
        .sum()
        .rename(columns={"p50": "forecast_4w"})
    )
    out = stock.merge(total, on=["store_id", "product_id"])
    weekly_need = (out["forecast_4w"] / 4).clip(lower=0.1)
    out["weeks_of_cover"] = (out["stock_on_hand"] / weekly_need).round(2)
    out["status"] = np.select(
        [
            out["weeks_of_cover"] < STOCKOUT_BELOW_WEEKS,
            out["weeks_of_cover"] > OVERSTOCK_ABOVE_WEEKS,
        ],
        ["stockout_risk", "overstock"],
        default="ok",
    )
    out["forecast_4w"] = out["forecast_4w"].round(1)
    columns = ["store_id", "product_id", "stock_on_hand", "forecast_4w", "weeks_of_cover", "status"]
    return out[columns]
