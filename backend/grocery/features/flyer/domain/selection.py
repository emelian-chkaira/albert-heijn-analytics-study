"""Business rules for the weekly flyer (the folder with this week's Bonus offers).

A category manager picks about a dozen products and a discount for each. This
module does the same with explicit rules, so every choice can be explained:

  1. A product is BLOCKED when it is already on promotion next week, or was
     promoted in the last 3 weeks (promoting it again trains customers to wait).
  2. For every other product and every discount level the demand model has
     predicted the units of the flyer week. From that: extra units, extra revenue
     and EXTRA GROSS MARGIN compared with no promotion.
  3. Only discounts that keep the price at least 5% above cost are allowed. The
     best discount is the one with the highest extra margin.
  4. The score of a product is its extra margin, raised when branches hold
     surplus stock (the promotion clears it) and lowered when branches are
     likely to run out (a flyer item that is not on the shelf is a bad flyer).
  5. Products at stock-out risk in most of the network are dropped.
  6. The best products are taken, at most 3 per category, until the flyer is full.
  7. If fewer than a full flyer's worth of products add margin, up to 4 TRAFFIC
     BUILDERS fill the rest: products that win clearly more units and revenue at
     a small margin cost (a flyer also exists to bring people into the store).
     They are labelled, so nobody mistakes them for margin drivers.
"""

from dataclasses import dataclass

import numpy as np
import pandas as pd

# Only discount levels the demand model has seen in its training data (15, 20 and 25%).
# A tree model cannot extrapolate: asked about 10% it answers as for 15%, which would
# make the cheapest discount always look best.
DISCOUNTS = (0.15, 0.20, 0.25)
FLYER_SIZE = 12
MAX_PER_CATEGORY = 3
MIN_MARGIN = 1.05  # promotional price must be at least cost x 1.05
COOLDOWN_WEEKS = 3
STOCKOUT_LIMIT = 0.5  # drop a product when this share of its volume is at stock-out risk
MAX_TRAFFIC_BUILDERS = 4
OVERSTOCK_WEIGHT = 0.5
STOCKOUT_WEIGHT = 0.8


@dataclass(frozen=True)
class FlyerPlan:
    items: pd.DataFrame  # the flyer, rank 1 = best
    excluded: pd.DataFrame  # product_id, reason: why every other product is not in it


def blocked_products(promo_calendar: pd.DataFrame, flyer_week: pd.Timestamp) -> dict[int, str]:
    """Products that must not be promoted in ``flyer_week``, with the reason."""
    promoted = promo_calendar[promo_calendar["discount"] > 0]
    reasons: dict[int, str] = {}
    start = flyer_week - pd.Timedelta(weeks=COOLDOWN_WEEKS)
    for product_id in promoted.loc[
        (promoted["week_start"] >= start) & (promoted["week_start"] < flyer_week), "product_id"
    ]:
        reasons[int(product_id)] = f"Promoted in the last {COOLDOWN_WEEKS} weeks"
    for product_id in promoted.loc[promoted["week_start"] == flyer_week, "product_id"]:
        reasons[int(product_id)] = "Already on promotion that week"
    return reasons


def stock_pressure(risks: pd.DataFrame) -> pd.DataFrame:
    """Per product: share of its forecast volume at stock-out risk / in surplus."""
    weight = risks["forecast_4w"].clip(lower=0.1)
    frame = pd.DataFrame(
        {
            "product_id": risks["product_id"],
            "w": weight,
            "stockout": weight * (risks["status"] == "stockout_risk"),
            "overstock": weight * (risks["status"] == "overstock"),
        }
    )
    total = frame.groupby("product_id").sum()
    return pd.DataFrame(
        {
            "stockout_share": total["stockout"] / total["w"],
            "overstock_share": total["overstock"] / total["w"],
        }
    ).reset_index()


def plan_flyer(
    products: pd.DataFrame,  # id, name, category, base_price, unit_cost
    demand: pd.DataFrame,  # product_id, base_units, units_10, units_15, ... (whole network)
    stock: pd.DataFrame,  # product_id, stockout_share, overstock_share
    blocked: dict[int, str],
    size: int = FLYER_SIZE,
) -> FlyerPlan:
    table = (
        products.rename(columns={"id": "product_id"})
        .merge(demand, on="product_id")
        .merge(stock, on="product_id", how="left")
        .fillna({"stockout_share": 0.0, "overstock_share": 0.0})
        .set_index("product_id", drop=False)
    )
    price, cost, base = table["base_price"], table["unit_cost"], table["base_units"]

    # Extra margin of every discount level, in one table: products x discounts.
    margin = pd.DataFrame(index=table.index, columns=list(DISCOUNTS), dtype=float)
    for d in DISCOUNTS:
        promo = table[f"units_{round(d * 100)}"]
        extra = promo * (price * (1 - d) - cost) - base * (price - cost)
        allowed = price * (1 - d) >= cost * MIN_MARGIN
        margin[d] = extra.where(allowed, -np.inf)
    best_discount = margin.idxmax(axis=1).astype(float)
    best_margin = margin.max(axis=1)

    promo_units = pd.Series(
        [table.at[i, f"units_{round(best_discount[i] * 100)}"] for i in table.index],
        index=table.index,
    )
    offer_price = (price * (1 - best_discount)).round(2)
    table = table.assign(
        discount=best_discount,
        offer_price=offer_price,
        promo_units=promo_units,
        extra_units=promo_units - base,
        uplift=promo_units / base.clip(lower=0.1) - 1,
        extra_revenue=promo_units * offer_price - base * price,
        extra_margin=best_margin,
    )
    table["score"] = (
        table["extra_margin"]
        * (1 + OVERSTOCK_WEIGHT * table["overstock_share"])
        * (1 - STOCKOUT_WEIGHT * table["stockout_share"])
    )

    # The whole ladder, so the choice of discount is visible and can be questioned.
    table["ladder"] = [
        [
            {"discount": d, "units": float(table.at[i, f"units_{round(d * 100)}"]),
             "extra_margin": None if not np.isfinite(margin.at[i, d]) else float(margin.at[i, d])}
            for d in DISCOUNTS
        ]
        for i in table.index
    ]  # fmt: skip

    excluded: dict[int, str] = {}
    drivers, builders = [], []
    for pid, row in table.iterrows():
        if pid in blocked:
            excluded[pid] = blocked[pid]
        elif row["stockout_share"] > STOCKOUT_LIMIT:
            excluded[pid] = (
                f"Likely to run out in {row['stockout_share']:.0%} of the network's volume"
            )
        elif not np.isfinite(row["extra_margin"]):
            excluded[pid] = "No discount level keeps the price above cost + 5%"
        elif row["extra_margin"] > 0:
            drivers.append(pid)
        elif row["extra_revenue"] > 0 and row["extra_units"] > 0:
            builders.append(pid)
        else:
            excluded[pid] = "A promotion would add neither margin nor revenue"

    chosen: list[int] = []
    per_category: dict[str, int] = {}

    def take(pid: int, limit: int) -> bool:
        category = table.at[pid, "category"]
        if len(chosen) >= limit:
            excluded[pid] = f"Not among the {limit} best"
        elif per_category.get(category, 0) >= MAX_PER_CATEGORY:
            excluded[pid] = f"Category limit reached ({MAX_PER_CATEGORY} per category)"
        else:
            chosen.append(pid)
            per_category[category] = per_category.get(category, 0) + 1
            return True
        return False

    for pid in sorted(drivers, key=lambda i: -table.at[i, "score"]):
        take(pid, size)
    n_drivers = len(chosen)
    # Traffic builders: most extra units first, only to fill what margin drivers left empty.
    for pid in sorted(builders, key=lambda i: -table.at[i, "extra_units"]):
        take(pid, min(size, n_drivers + MAX_TRAFFIC_BUILDERS))

    items = table.loc[chosen].copy()
    items["rank"] = range(1, len(items) + 1)
    items["role"] = ["margin driver"] * n_drivers + ["traffic builder"] * (len(chosen) - n_drivers)
    items["reason"] = [_reason(row) for _, row in items.iterrows()]
    columns = [
        "rank", "product_id", "role", "discount", "offer_price", "base_units", "promo_units",
        "extra_units", "uplift", "extra_revenue", "extra_margin", "overstock_share",
        "stockout_share", "ladder", "reason",
    ]  # fmt: skip
    return FlyerPlan(
        items.reset_index(drop=True)[columns],
        pd.DataFrame({"product_id": list(excluded), "reason": list(excluded.values())}),
    )


def _reason(row: pd.Series) -> str:
    margin = row["extra_margin"]
    text = (
        f"At {row['discount']:.0%} off the model expects {row['promo_units']:,.0f} units "
        f"instead of {row['base_units']:,.0f} ({row['uplift']:+.0%}), "
        + (
            f"adding about EUR {margin:,.0f} gross margin."
            if margin > 0
            else f"adding EUR {row['extra_revenue']:,.0f} revenue at a margin cost of "
            f"EUR {-margin:,.0f}: a traffic builder."
        )
    )
    if row["overstock_share"] >= 0.2:
        text += f" Surplus stock in branches that sell {row['overstock_share']:.0%} of its volume."
    if row["stockout_share"] >= 0.2:
        text += f" Watch supply: {row['stockout_share']:.0%} of its volume is at stock-out risk."
    return text


def branch_orders(
    store_demand: pd.DataFrame,  # store_id, product_id, base_units, promo_units, high_units
    stock: pd.DataFrame,  # store_id, product_id, stock_on_hand
) -> pd.DataFrame:
    """How many units each branch should add to cover the flyer week.

    Covers the high-demand case (the p90 forecast), so a flyer item does not
    sell out on the second day.
    """
    out = store_demand.merge(stock, on=["store_id", "product_id"], how="left")
    out["stock_on_hand"] = out["stock_on_hand"].fillna(0).astype(int)
    out["order_units"] = np.maximum(np.ceil(out["high_units"]) - out["stock_on_hand"], 0).astype(
        int
    )
    return out.round(2)
