"""Use cases of the flyer feature."""

from dataclasses import dataclass

import pandas as pd

from grocery.features.flyer.application.ports import ModelSource
from grocery.features.flyer.domain.selection import (
    DISCOUNTS,
    blocked_products,
    branch_orders,
    plan_flyer,
    stock_pressure,
)


@dataclass(frozen=True)
class FlyerResult:
    week_start: pd.Timestamp
    items: pd.DataFrame
    orders: pd.DataFrame
    excluded: pd.DataFrame
    report: dict  # totals and the reason every other product was left out


class BuildFlyer:
    """Choose next week's flyer with the demand model, then work out branch orders."""

    def __init__(self, store: ModelSource) -> None:
        self._store = store

    def execute(
        self, products: pd.DataFrame, risks: pd.DataFrame, promo_calendar: pd.DataFrame
    ) -> FlyerResult:
        model, serving = self._store.load()
        week = serving[serving["horizon"] == 1].reset_index(drop=True)
        flyer_week = week["target_week"].iloc[0]

        # What each store would sell of each product that week, with and without a discount.
        base = model.predict(week)["p50"]
        scenarios = {d: model.predict(week.assign(promo_target=d)) for d in DISCOUNTS}
        per_store = week[["store_id", "product_id"]].assign(base_units=base)
        demand = per_store.groupby("product_id", as_index=False)["base_units"].sum()
        for d, predicted in scenarios.items():
            demand[f"units_{round(d * 100)}"] = (
                per_store.assign(u=predicted["p50"]).groupby("product_id")["u"].sum().to_numpy()
            )

        plan = plan_flyer(
            products[["id", "name", "category", "base_price", "unit_cost"]],
            demand,
            stock_pressure(risks),
            blocked_products(promo_calendar, flyer_week),
        )

        # Branch orders: the chosen discount's demand, store by store.
        chosen = plan.items.set_index("product_id")["discount"]
        rows = []
        for d in sorted(set(chosen)):
            mask = week["product_id"].isin(chosen.index[chosen == d])
            rows.append(
                week.loc[mask, ["store_id", "product_id"]].assign(
                    base_units=base[mask], promo_units=scenarios[d]["p50"][mask],
                    high_units=scenarios[d]["p90"][mask],
                )
            )  # fmt: skip
        orders = branch_orders(pd.concat(rows), risks[["store_id", "product_id", "stock_on_hand"]])

        drivers = plan.items[plan.items["role"] == "margin driver"]
        builders = plan.items[plan.items["role"] == "traffic builder"]
        names = products.set_index("id")["name"]
        report = {
            "week_start": str(flyer_week.date()),
            "items": int(len(plan.items)),
            "margin_drivers": int((plan.items["role"] == "margin driver").sum()),
            "traffic_builders": int((plan.items["role"] == "traffic builder").sum()),
            "extra_units": float(plan.items["extra_units"].sum()),
            "extra_revenue": float(plan.items["extra_revenue"].sum()),
            "extra_margin": float(plan.items["extra_margin"].sum()),
            "driver_margin": float(drivers["extra_margin"].sum()),
            "builder_margin_cost": float(-builders["extra_margin"].sum()),
            "avg_discount": float(plan.items["discount"].mean()),
            "branch_order_units": int(orders["order_units"].sum()),
            "excluded": [
                {"product": names[int(p)], "reason": r}
                for p, r in zip(plan.excluded["product_id"], plan.excluded["reason"], strict=True)
            ],
        }
        return FlyerResult(flyer_week, plan.items, orders, plan.excluded, report)
