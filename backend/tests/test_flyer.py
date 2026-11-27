"""The weekly flyer: pure selection rules, then the stored result."""

import pandas as pd

from grocery.features.flyer.domain.selection import (
    COOLDOWN_WEEKS,
    DISCOUNTS,
    MAX_PER_CATEGORY,
    blocked_products,
    branch_orders,
    plan_flyer,
    stock_pressure,
)

WEEK = pd.Timestamp("2026-11-09")


def _products(n=8, category="A", price=2.0, cost=1.2):
    return pd.DataFrame(
        {
            "id": range(1, n + 1),
            "name": [f"p{i}" for i in range(1, n + 1)],
            "category": category,
            "base_price": price,
            "unit_cost": cost,
        }
    )


def _demand(products, base=100.0, lift=2.0):
    demand = pd.DataFrame({"product_id": products["id"], "base_units": base})
    for d in DISCOUNTS:
        demand[f"units_{round(d * 100)}"] = base * lift
    return demand


def _no_stock_problems(products):
    return pd.DataFrame(
        {"product_id": products["id"], "stockout_share": 0.0, "overstock_share": 0.0}
    )


def test_a_category_never_gets_more_than_its_share_of_the_flyer():
    products = _products(8)
    plan = plan_flyer(products, _demand(products), _no_stock_problems(products), {})
    assert len(plan.items) == MAX_PER_CATEGORY
    assert (plan.excluded["reason"].str.contains("Category limit")).sum() == 5


def test_products_on_promotion_or_recently_promoted_are_blocked():
    calendar = pd.DataFrame(
        {
            "product_id": [1, 2, 3],
            "week_start": [WEEK, WEEK - pd.Timedelta(weeks=COOLDOWN_WEEKS - 1),
                           WEEK - pd.Timedelta(weeks=COOLDOWN_WEEKS + 2)],
            "discount": [0.2, 0.2, 0.2],
        }
    )  # fmt: skip
    blocked = blocked_products(calendar, WEEK)
    assert set(blocked) == {1, 2}  # product 3 was promoted long ago
    assert "Already" in blocked[1] and "last" in blocked[2]


def test_the_discount_with_the_highest_extra_margin_wins_and_respects_the_cost_floor():
    products = _products(1, price=2.0, cost=1.6)  # 25% off gives 1.50, below cost x 1.05
    demand = pd.DataFrame({"product_id": [1], "base_units": [100.0]})
    for d, units in zip(DISCOUNTS, (200.0, 220.0, 400.0), strict=True):
        demand[f"units_{round(d * 100)}"] = units
    plan = plan_flyer(products, demand, _no_stock_problems(products), {})
    assert plan.items["discount"].iloc[0] in DISCOUNTS[:2]  # the 25% option is not allowed
    ladder = plan.items["ladder"].iloc[0]
    assert ladder[-1]["extra_margin"] is None  # shown as not allowed, not hidden


def test_a_promotion_that_loses_money_is_labelled_a_traffic_builder_not_a_margin_driver():
    products = _products(1, price=2.0, cost=1.5)  # a discount cannot pay back in margin
    plan = plan_flyer(products, _demand(products, lift=1.5), _no_stock_problems(products), {})
    assert plan.items["role"].tolist() == ["traffic builder"]
    assert plan.items["extra_margin"].iloc[0] < 0 < plan.items["extra_revenue"].iloc[0]


def test_products_that_will_run_out_are_left_out_with_a_reason():
    products = _products(2, category="A")
    stock = _no_stock_problems(products).assign(stockout_share=[0.9, 0.0])
    plan = plan_flyer(products, _demand(products), stock, {})
    assert plan.items["product_id"].tolist() == [2]
    assert "run out" in plan.excluded.loc[plan.excluded["product_id"] == 1, "reason"].iloc[0]


def test_stock_pressure_weights_branches_by_forecast_volume():
    risks = pd.DataFrame(
        {
            "product_id": [1, 1],
            "forecast_4w": [90.0, 10.0],
            "status": ["stockout_risk", "ok"],
        }
    )
    assert stock_pressure(risks)["stockout_share"].iloc[0] == 0.9


def test_branch_orders_cover_the_high_demand_case_and_never_go_negative():
    demand = pd.DataFrame(
        {"store_id": [1, 2], "product_id": [1, 1], "base_units": [10, 10],
         "promo_units": [20, 20], "high_units": [30.2, 30.2]}
    )  # fmt: skip
    stock = pd.DataFrame({"store_id": [1, 2], "product_id": [1, 1], "stock_on_hand": [5, 100]})
    orders = branch_orders(demand, stock).set_index("store_id")
    assert orders.loc[1, "order_units"] == 26  # ceil(30.2) - 5
    assert orders.loc[2, "order_units"] == 0


def test_the_stored_flyer_is_complete_and_consistent(client):
    data = client.get("/api/flyer").json()
    assert data["summary"]["items"] == len(data["items"]) <= 12
    assert data["summary"]["margin_drivers"] + data["summary"]["traffic_builders"] == len(
        data["items"]
    )
    for item in data["items"]:
        assert item["offer_price"] < item["regular_price"]
        assert item["promo_units"] > 0 and len(item["ladder"]) == len(DISCOUNTS)
        assert item["role"] in {"margin driver", "traffic builder"}
    assert data["excluded"], "every product left out has a reason"


def test_branch_orders_belong_to_flyer_products(client):
    flyer_products = {i["product"] for i in client.get("/api/flyer").json()["items"]}
    orders = client.get("/api/flyer/orders", params={"store_id": 1}).json()
    assert orders and {o["product"] for o in orders} <= flyer_products
    assert all(o["order_units"] >= 0 for o in orders)


def test_personal_flyer_is_ordered_and_uses_flyer_products_only(client):
    flyer_products = {i["product"] for i in client.get("/api/flyer").json()["items"]}
    first = client.get("/api/customers", params={"limit": 1}).json()["items"][0]["id"]
    picks = client.get(f"/api/customers/{first}").json()["flyer"]
    assert [p["rank"] for p in picks] == list(range(1, len(picks) + 1))
    assert {p["product"] for p in picks} <= flyer_products
    assert [p["match"] for p in picks] == sorted((p["match"] for p in picks), reverse=True)


def test_a_personal_offer_never_repeats_a_flyer_product(pipeline_run):
    import pandas as pd

    flyer = pd.read_sql("select product_id from flyer_items", pipeline_run["engine"])
    offers = pd.read_sql("select product_id from offers", pipeline_run["engine"])
    assert not set(flyer["product_id"]) & set(offers["product_id"])


def test_planned_promotions_are_listed_beside_the_model_picks(client):
    data = client.get("/api/flyer").json()
    planned = {p["product_id"] for p in data["planned"]}
    assert not planned & {i["product_id"] for i in data["items"]}
    assert all(0 < p["offer_price"] < p["regular_price"] for p in data["planned"])
