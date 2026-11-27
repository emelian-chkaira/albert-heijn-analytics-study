"""Pricing, promotion and assortment analyses for a grocery shop."""

import pandas as pd

from grocery.features.lab.domain import retail
from grocery.features.lab.domain.registry import Param, analysis
from grocery.features.warehouse.infrastructure.duck import Warehouse
from grocery.shared.artifacts import chart, heatmap, result, table
from grocery.shared.errors import InvalidRequestError

NEEDS = ("week_start", "branch", "product", "category", "units", "price", "on_promo",
         "revenue", "margin")


def _require(db: Warehouse) -> None:
    if missing := [c for c in NEEDS if c not in db.schema]:
        raise InvalidRequestError(
            f"This analysis needs the weekly product sales dataset (missing: {', '.join(missing)})"
        )


@analysis(
    title="Price elasticity", category="Pricing and promotions", dataset="weekly_product",
    description="How strongly units react to price, from price changes of the same product.",
    params=(Param("level", "Estimate per", type="choice", default="category",
                  choices=("category", "tier", "product")),),
    example={"level": "category"},
)
def price_elasticity(db: Warehouse, level: str = "category") -> dict:
    _require(db)
    frame = db.fetch(
        f"SELECT {db.column(level)} AS level, branch || ' | ' || product AS unit, units, price "
        "FROM data WHERE units > 0"
    )
    rows = []
    for name, part in frame.groupby("level"):
        if estimate := retail.elasticity(part):
            rows.append({level: name, **estimate})
    if not rows:
        raise InvalidRequestError("Prices never changed enough to estimate elasticity")
    out = pd.DataFrame(rows).sort_values("elasticity").reset_index(drop=True)
    first = out.iloc[0]
    return result(
        [f"Most price-sensitive: {first[level]} (elasticity {first['elasticity']:.2f}: 1% cheaper "
         f"goes with about {abs(first['elasticity']):.2f}% more units).",
         "Below -1 is elastic. Weeks without sales are left out.",
         "Prices here change only through simulated promotions; with real data, season and "
         "advertising would also need to be controlled for."],
        chart("Elasticity", "bar", out, level, ["elasticity"]),
        table("Estimates with 95% intervals", out),
    )


@analysis(
    title="Promotion effect", category="Pricing and promotions", dataset="weekly_product",
    description="An average promotion week against an average normal week, per product.",
    params=(),
    example={},
)
def promotion_effect(db: Warehouse) -> dict:
    _require(db)
    frame = db.fetch(
        "SELECT product, on_promo, count(DISTINCT week_start) AS weeks, avg(units) AS units, "
        "avg(revenue) AS revenue, avg(margin) AS margin FROM data GROUP BY 1, 2"
    )
    out = retail.promo_effect(frame)
    if out.empty:
        raise InvalidRequestError("There are no promotion weeks to compare")
    gaining = int((out["margin_change_per_week"] > 0).sum())
    return result(
        [f"Median unit uplift in a promotion week: {out['units_uplift_pct'].median():.0f}%.",
         f"{gaining} of {len(out)} products earn more margin per branch-week on promotion.",
         "Stockpiling and switching from other products are not measured, so the true effect "
         "is likely smaller."],
        chart("Margin change per branch-week", "bar", pd.concat([out.head(8), out.tail(8)]),
              "product", ["margin_change_per_week"]),
        table("Promotion against normal weeks", out),
    )


@analysis(
    title="ABC/XYZ inventory classes", category="Products", dataset="weekly_product",
    description="Revenue importance (ABC) against how predictable weekly demand is (XYZ).",
    params=(),
    example={},
)
def abc_xyz(db: Warehouse) -> dict:
    _require(db)
    weekly = db.fetch(
        "SELECT product, week_start, sum(units)::DOUBLE AS units, "
        "sum(revenue)::DOUBLE AS revenue FROM data GROUP BY 1, 2"
    )
    out = retail.abc_xyz(weekly)
    matrix = pd.crosstab(out["abc"], out["xyz"]).reindex(
        index=["A", "B", "C"], columns=["X", "Y", "Z"], fill_value=0
    )
    return result(
        [f"{int(matrix.loc['A'].sum())} products are class A; "
         f"{int(matrix.loc['A', 'X'])} of those also have very steady demand (AX).",
         "AX: automate replenishment. AZ: watch closely. CZ: consider dropping or ordering "
         "on demand.",
         "X, Y, Z: weekly variation up to 25%, up to 35%, and above."],
        heatmap("Number of products per class", matrix),
        table("Products", out),
    )
