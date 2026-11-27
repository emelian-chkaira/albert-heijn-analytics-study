"""Feature engineering for the demand forecast (pure pandas, no I/O).

One training row answers: "standing at the end of week t (the origin), how many
units of this product will this store sell in week t+h (the target)?"

Two kinds of features, and the difference matters:

  * history features   only use sales up to and including week t
                       (lags, rolling averages). Using anything later is leakage.
  * calendar features  describe the target week and are known in advance
                       (time of year, planned promotion, holiday).

The same function builds rows for training (target known) and for serving
(origin = last week of data, target in the future, ``y`` is NaN).
"""

import numpy as np
import pandas as pd

HORIZONS = (1, 2, 3, 4)
MIN_HISTORY = 13  # weeks of history needed before a row is usable

FEATURES = [
    "store_id", "product_id", "category_code", "base_price", "horizon",
    "lag_0", "lag_1", "lag_2", "lag_3",
    "roll_mean_4", "roll_mean_8", "roll_mean_13", "roll_std_8",
    "units_last_year", "promo_now", "promo_target",
    "woy_sin", "woy_cos", "holiday_target",
]  # fmt: skip
CATEGORICAL = ["store_id", "product_id", "category_code"]


def build_features(
    weekly: pd.DataFrame,
    promo_calendar: pd.DataFrame,
    products: pd.DataFrame,
    horizons: tuple[int, ...] = HORIZONS,
) -> pd.DataFrame:
    """Return one row per (store, product, origin week, horizon)."""
    df = weekly.sort_values(["store_id", "product_id", "week_start"]).reset_index(drop=True)
    series = df.groupby(["store_id", "product_id"], sort=False)["units"]

    # History as of the origin week. shift(k) moves values k weeks down, so
    # lag_0 is the origin week itself and lag_3 is three weeks before it.
    for k in range(4):
        df[f"lag_{k}"] = series.shift(k)
    for window in (4, 8, 13):
        df[f"roll_mean_{window}"] = series.transform(lambda s, w=window: s.rolling(w).mean())
    df["roll_std_8"] = series.transform(lambda s: s.rolling(8).std())
    df["promo_now"] = df["discount"]

    frames = []
    for h in horizons:
        f = df.copy()
        f["horizon"] = h
        f["target_week"] = f["week_start"] + pd.Timedelta(weeks=h)
        f["y"] = series.shift(-h)  # the answer: units h weeks after the origin
        # Same calendar week one year before the target: 52 - h weeks before the origin.
        f["units_last_year"] = series.shift(52 - h)
        frames.append(f)
    out = pd.concat(frames, ignore_index=True)
    out = out[out["roll_mean_13"].notna()].rename(columns={"week_start": "origin_week"})

    # Calendar features of the target week.
    planned = promo_calendar.rename(
        columns={"week_start": "target_week", "discount": "promo_target"}
    )
    out = out.merge(planned, how="left", on=["product_id", "target_week"])
    out["promo_target"] = out["promo_target"].fillna(0.0)
    week_of_year = out["target_week"].dt.isocalendar().week.astype(int)
    out["woy_sin"] = np.sin(2 * np.pi * week_of_year / 52)
    out["woy_cos"] = np.cos(2 * np.pi * week_of_year / 52)
    out["holiday_target"] = (week_of_year >= 51).astype(int)

    # Product attributes. Categories become small integers for the tree model.
    attrs = products[["id", "category", "base_price"]].rename(columns={"id": "product_id"})
    attrs["category_code"] = attrs["category"].astype("category").cat.codes
    out = out.merge(attrs[["product_id", "category_code", "base_price"]], on="product_id")

    return out[["origin_week", "target_week", "y", *FEATURES]].reset_index(drop=True)
