"""Build the analysis datasets from the shop's tables (pure pandas, no database)."""

import numpy as np
import pandas as pd

CHURN_WINDOW_DAYS = 56
ACTIVE_BEFORE_DAYS = 28


def _category(values: pd.Series) -> pd.Series:
    return values.astype("category")


def sales_lines(
    transactions: pd.DataFrame,
    products: pd.DataFrame,
    stores: pd.DataFrame,
    promo_calendar: pd.DataFrame,
) -> pd.DataFrame:
    p = products.set_index("id")
    s = stores.set_index("id")
    label = s["city"] + " - " + s["name"].str.replace("Albert Heijn ", "", regex=False)
    t = transactions.reset_index(drop=True)
    pid, sid = t["product_id"], t["store_id"]

    discount = t[["product_id", "week_start"]].merge(
        promo_calendar[["product_id", "week_start", "discount"]],
        on=["product_id", "week_start"],
        how="left",
    )["discount"]
    revenue = (t["quantity"] * t["unit_price"]).round(2)
    cost = (t["quantity"] * pid.map(p["unit_cost"])).round(2)

    out = pd.DataFrame(
        {
            "date": pd.to_datetime(t["date"]),
            "week_start": pd.to_datetime(t["week_start"]),
            "basket_id": t.groupby(["customer_id", "date", "store_id"], sort=False).ngroup() + 1,
            "customer_id": t["customer_id"],
            "branch": _category(sid.map(label)),
            "city": _category(sid.map(s["city"])),
            "catchment": _category(sid.map(s["catchment"])),
            "product": _category(pid.map(p["name"])),
            "brand": _category(pid.map(p["brand"])),
            "category": _category(pid.map(p["category"])),
            "tier": _category(pid.map(p["tier"])),
            "quantity": t["quantity"],
            "unit_price": t["unit_price"],
            "revenue": revenue,
            "cost": cost,
            "margin": (revenue - cost).round(2),
            "discount": discount.fillna(0.0).to_numpy(),
            "on_promo": t["on_promo"].astype(bool),
        }
    )
    return out


def baskets(lines: pd.DataFrame) -> pd.DataFrame:
    work = lines.assign(promo_items=lines["quantity"].where(lines["on_promo"], 0))
    out = work.groupby("basket_id", sort=True).agg(
        date=("date", "first"),
        week_start=("week_start", "first"),
        customer_id=("customer_id", "first"),
        branch=("branch", "first"),
        city=("city", "first"),
        catchment=("catchment", "first"),
        items=("quantity", "sum"),
        lines=("quantity", "size"),
        categories=("category", "nunique"),
        revenue=("revenue", "sum"),
        margin=("margin", "sum"),
        promo_items=("promo_items", "sum"),
    )
    out["promo_share"] = (out.pop("promo_items") / out["items"]).round(4)
    out["weekday"] = out["date"].dt.day_name()
    out[["revenue", "margin"]] = out[["revenue", "margin"]].round(2)
    return out.reset_index()


def weekly_product(
    weekly: pd.DataFrame, products: pd.DataFrame, stores: pd.DataFrame
) -> pd.DataFrame:
    p = products.set_index("id")
    s = stores.set_index("id")
    label = s["city"] + " - " + s["name"].str.replace("Albert Heijn ", "", regex=False)
    pid, sid = weekly["product_id"], weekly["store_id"]
    base = pid.map(p["base_price"])
    price = (base * (1 - weekly["discount"])).round(2)
    return pd.DataFrame(
        {
            "week_start": pd.to_datetime(weekly["week_start"]),
            "branch": _category(sid.map(label)),
            "catchment": _category(sid.map(s["catchment"])),
            "product": _category(pid.map(p["name"])),
            "category": _category(pid.map(p["category"])),
            "tier": _category(pid.map(p["tier"])),
            "units": weekly["units"],
            "price": price,
            "base_price": base,
            "discount": weekly["discount"],
            "on_promo": weekly["discount"] > 0,
            "revenue": weekly["revenue"].round(2),
            "margin": (weekly["revenue"] - weekly["units"] * pid.map(p["unit_cost"])).round(2),
        }
    )


def customers(
    lines: pd.DataFrame, segments: pd.DataFrame, window_days: int = CHURN_WINDOW_DAYS
) -> pd.DataFrame:
    """One row per customer, measured BEFORE the cut-off so 'lapsed' can be predicted fairly.

    'lapsed' is only filled for customers who still visited in the four weeks before
    the cut-off. Someone who had already stopped is not a prediction, and counting
    them would make any model look far better than it is.

    ``segments`` has the columns customer_id and segment. No hidden simulation
    label is ever used.
    """
    cutoff = lines["date"].max() - pd.Timedelta(days=window_days)
    past = lines[lines["date"] <= cutoff]
    came_back = set(lines.loc[lines["date"] > cutoff, "customer_id"])

    work = past.assign(
        premium=past["revenue"].where(past["tier"] == "premium", 0.0),
        value_tier=past["revenue"].where(past["tier"] == "value", 0.0),
        plant=past["revenue"].where(past["category"] == "Plant-based", 0.0),
        promo=past["revenue"].where(past["on_promo"], 0.0),
        weekend=past["revenue"].where(past["date"].dt.dayofweek >= 5, 0.0),
        recent=past["revenue"].where(past["date"] > cutoff - pd.Timedelta(days=window_days), 0.0),
        earlier=past["revenue"].where(
            (past["date"] <= cutoff - pd.Timedelta(days=window_days))
            & (past["date"] > cutoff - pd.Timedelta(days=2 * window_days)),
            0.0,
        ),
    )
    g = work.groupby("customer_id")
    out = g.agg(
        visits=("basket_id", "nunique"),
        first_visit=("date", "min"),
        last_visit=("date", "max"),
        items=("quantity", "sum"),
        total_spend=("revenue", "sum"),
        total_margin=("margin", "sum"),
        distinct_products=("product", "nunique"),
        premium=("premium", "sum"),
        value_tier=("value_tier", "sum"),
        plant=("plant", "sum"),
        promo=("promo", "sum"),
        weekend=("weekend", "sum"),
        spend_last_8_weeks=("recent", "sum"),
        spend_previous_8_weeks=("earlier", "sum"),
    )
    tenure = (cutoff - out["first_visit"]).dt.days + 1
    out["tenure_days"] = tenure
    out["days_since_last_visit"] = (cutoff - out["last_visit"]).dt.days
    out["visits_per_week"] = (out["visits"] / np.maximum(tenure / 7, 1)).round(3)
    out["avg_basket_value"] = (out["total_spend"] / out["visits"]).round(2)
    out["avg_items"] = (out.pop("items") / out["visits"]).round(2)
    for column, name in (
        ("premium", "premium_share"),
        ("value_tier", "value_share"),
        ("plant", "plant_based_share"),
        ("promo", "promo_share"),
        ("weekend", "weekend_share"),
    ):
        out[name] = (out.pop(column) / out["total_spend"]).round(4)
    money = ["total_spend", "total_margin", "spend_last_8_weeks", "spend_previous_8_weeks"]
    out[money] = out[money].round(2)

    home = (
        past.groupby(["customer_id", "branch", "catchment"], observed=True)
        .size()
        .reset_index(name="n")
        .sort_values(["customer_id", "n"], ascending=[True, False])
        .drop_duplicates("customer_id")
        .set_index("customer_id")
    )
    out["main_branch"] = home["branch"].astype(str)
    out["catchment"] = home["catchment"].astype(str)
    out["segment"] = segments.set_index("customer_id")["segment"].reindex(out.index)
    outcome = pd.Series(np.where(out.index.isin(came_back), "no", "yes"), index=out.index)
    out["lapsed"] = outcome.where(out["days_since_last_visit"] < ACTIVE_BEFORE_DAYS)
    return out.drop(columns=["first_visit", "last_visit"]).reset_index()
