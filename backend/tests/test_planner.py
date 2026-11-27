"""The flyer planner: calendar rules, planning rules, measurement and the API."""

from datetime import date, timedelta

import pandas as pd
import pytest

from grocery.features.planner.domain import planning, review
from grocery.features.planner.domain.events import easter, events_between

WEEKS = [date(2026, 11, 9) + timedelta(weeks=i) for i in range(4)]


def test_calendar_dates_follow_the_rules():
    assert easter(2026) == date(2026, 4, 5)
    assert easter(2027) == date(2027, 3, 28)
    events = {(e.key, e.end.year): e for e in events_between(date(2026, 11, 1), date(2027, 12, 31))}
    assert events["black_friday", 2026].end == date(2026, 11, 27)
    assert events["carnaval", 2027].end == date(2027, 2, 9)  # Shrove Tuesday
    assert events["mothers_day", 2027].end == date(2027, 5, 9)
    assert events["sinterklaas", 2026].covers("Pure chocolade", "Snacks")
    assert not events["sinterklaas", 2026].covers("Tofu", "Plant-based")


def _world(count: int = 6, uplift: float = 2.0, cost: float = 0.5):
    products = pd.DataFrame(
        {"id": range(1, count + 1), "name": [f"Item {i}" for i in range(1, count + 1)],
         "category": ["A", "B"] * (count // 2), "base_price": 2.0, "unit_cost": cost}
    )  # fmt: skip
    demand = pd.DataFrame(
        [
            {"week_start": w, "product_id": p, "discount": d,
             "units": 100.0 * (1 if d == 0 else uplift), "high_units": 130.0}
            for w in WEEKS
            for p in products["id"]
            for d in (0.0, 0.15, 0.20, 0.25)
        ]
    )  # fmt: skip
    risks = pd.DataFrame(
        {"product_id": products["id"], "stock_on_hand": 50, "forecast_4w": 100.0, "status": "ok"}
    )
    return products, demand, risks


def _draft(settings: planning.Settings, history=None, risks=None, **world):
    products, demand, default_risks = _world(**world)
    rows = planning.candidates(demand, products, WEEKS, [], settings)
    rows = planning.score(
        rows, planning.stock_summary(default_risks if risks is None else risks), WEEKS, settings
    )
    if history is None:
        history = pd.DataFrame(columns=["product_id", "week_start", "discount"])
    return planning.draft(rows, WEEKS, history, settings)


def _chosen(week: dict) -> set[int]:
    return {e["product_id"] for e in week["entries"] if e["status"] in ("picked", "pinned")}


def test_a_product_waits_for_the_cooldown_before_returning():
    plan = _draft(planning.Settings(weeks=4, size=2, cooldown_weeks=1, max_per_category=5))
    for earlier, later in zip(plan, plan[1:], strict=False):
        assert not _chosen(earlier) & _chosen(later)


def test_past_and_planned_promotions_count():
    history = pd.DataFrame(
        {"product_id": [1, 2], "week_start": [WEEKS[0] - timedelta(weeks=1), WEEKS[0]],
         "discount": [0.2, 0.2]}
    )  # fmt: skip
    first = _draft(planning.Settings(weeks=4, size=6, max_per_category=6), history)[0]
    entries = {e["product_id"]: e for e in first["entries"]}
    assert entries[1]["status"] == "blocked" and "Promoted" in entries[1]["reason"]
    assert entries[2]["status"] == "planned"
    assert entries[1]["recent_promo"] and not entries[3]["recent_promo"]


def test_category_limit_pins_and_bans_are_respected():
    settings = planning.Settings(
        weeks=4, size=6, max_per_category=1, cooldown_weeks=0,
        pins=(planning.Pin(WEEKS[0], 5, 0.25),), bans=(planning.Ban(2),),
    )  # fmt: skip
    first = _draft(settings)[0]
    entries = {e["product_id"]: e for e in first["entries"]}
    assert entries[5]["status"] == "pinned" and entries[5]["discount"] == 0.25
    assert entries[2]["status"] == "blocked" and entries[2]["reason"] == "Removed by you"
    # Category A already holds the pin, so no second A item is picked.
    assert sum(e["category"] == "A" for e in first["entries"] if e["status"] != "blocked"
               and e["status"] != "available") == 1  # fmt: skip


def test_the_weekly_loss_limit_holds():
    # A tiny uplift and a thin margin: every promotion loses money.
    settings = planning.Settings(
        weeks=4, size=6, max_per_category=6, cooldown_weeks=0, max_weekly_loss=50,
        weight_margin=0, weight_volume=1,
    )  # fmt: skip
    for week in _draft(settings, uplift=1.1, cost=1.2):
        lost = sum(e["net_margin"] for e in week["entries"] if e["status"] == "picked")
        assert lost >= -50
        assert any("loss limit" in e["reason"] for e in week["entries"])


def test_moved_sales_lower_the_net_margin():
    products, demand, _ = _world()
    plain = planning.candidates(
        demand, products, WEEKS, [], planning.Settings(cannibalisation=0, pull_forward=0)
    )
    moved = planning.candidates(demand, products, WEEKS, [], planning.Settings())
    assert (plain["net_margin"] == plain["gross_margin"]).all()
    assert (moved["net_margin"] < plain["net_margin"]).all()


def test_products_about_to_run_out_stay_out_of_the_first_weeks():
    _, _, risks = _world()
    risks.loc[risks["product_id"] == 1, "status"] = "stockout_risk"
    plan = _draft(
        planning.Settings(weeks=4, size=6, max_per_category=6, cooldown_weeks=0), risks=risks
    )
    assert 1 not in _chosen(plan[0]) and 1 not in _chosen(plan[1])
    assert 1 in _chosen(plan[3])


def test_past_promotions_are_measured_against_quiet_weeks():
    weeks = [date(2026, 1, 5) + timedelta(weeks=i) for i in range(12)]
    units = [100] * 12
    units[5], units[6] = 200, 80  # a promotion week and the week after it
    sales = pd.DataFrame(
        {"week_start": weeks, "product_id": 1, "units": units,
         "discount": [0.2 if i == 5 else 0.0 for i in range(12)]}
    )  # fmt: skip
    products = pd.DataFrame(
        {"id": [1], "name": ["Item"], "category": ["A"], "base_price": [2.0], "unit_cost": [1.0]}
    )
    out = review.past_promotions(sales, products)
    assert len(out) == 1
    assert out["uplift"].iloc[0] == pytest.approx(200 / out["baseline"].iloc[0] - 1)
    assert out["dip"].iloc[0] < 0
    assert review.review(out)["promotions"] == 1


def test_the_api_drafts_and_keeps_plans(client):
    options = client.get("/api/planner/options").json()
    assert len(options["weeks"]) == 12 and options["events"]
    assert [a["weeks_ahead"] for a in options["accuracy"]] == list(range(1, 13))

    settings = {**options["defaults"], "weeks": 6, "size": 8}
    plan = client.post("/api/planner/plan", json=settings).json()
    assert len(plan["weeks"]) == 6
    for week in plan["weeks"]:
        picked = [e for e in week["entries"] if e["status"] == "picked"]
        assert len(picked) <= 8
        assert all(e["offer_price"] < e["base_price"] for e in picked)

    saved = client.post("/api/planner/plans", json={"name": "Test", "settings": settings})
    assert saved.status_code == 201 and saved.json()["totals"]["items"] > 0
    assert client.get("/api/planner/plans").json()[0]["name"] == "Test"
    assert client.delete(f"/api/planner/plans/{saved.json()['id']}").status_code == 204
    assert client.delete("/api/planner/plans/99999").status_code == 404

    assert client.get("/api/planner/published").json() is None
    published = client.post("/api/planner/published", json=settings)
    assert published.status_code == 201
    assert published.json()["week_start"] == options["weeks"][0]
    assert client.get("/api/planner/published").json()["items"] == published.json()["items"]
    assert client.delete("/api/planner/published").status_code == 204
    assert client.get("/api/planner/published").json() is None

    assert client.post("/api/planner/plan", json={"weeks": 40}).status_code == 422
    assert client.get("/api/planner/promotions").json()["promotions"] > 0
