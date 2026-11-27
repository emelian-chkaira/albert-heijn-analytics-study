"""Branch analysis: the insight rules, then the stored result."""

from grocery.features.branches.domain.insights import branch_insights, index

NETWORK = {"revenue_per_customer": 50.0, "growth": 0.0}


def _branch(**changes):
    base = {"spend_index": 100, "revenue_per_customer": 50.0, "growth": 0.0}
    return base | changes


def test_index_is_100_when_equal_and_handles_an_empty_network():
    assert index(10, 10) == 100
    assert index(15, 10) == 150
    assert index(5, 0) == 100


def test_a_branch_close_to_the_network_gets_a_neutral_message():
    text = branch_insights(_branch(), NETWORK, [], [], [], [])
    assert text == ["This branch performs close to the network average on every measure."]


def test_standout_and_weak_categories_are_named_with_their_shares():
    categories = [
        {"name": "Ready meals", "share": 0.2, "network_share": 0.1, "index": 200},
        {"name": "Produce", "share": 0.05, "network_share": 0.1, "index": 50},
    ]
    text = " ".join(branch_insights(_branch(), NETWORK, categories, [], [], []))
    assert "Ready meals is the standout category: 20%" in text
    assert "Produce under-performs" in text


def test_spend_growth_and_stock_findings_are_reported():
    text = branch_insights(
        _branch(spend_index=140, revenue_per_customer=70.0, growth=0.06),
        NETWORK, [], [], ["Milk", "Eggs"], ["Soup"],
    )  # fmt: skip
    joined = " ".join(text)
    assert "40% above the network average" in joined
    assert "ahead of the network" in joined
    assert "2 products are likely to run out" in joined and "Milk, Eggs" in joined
    assert "1 products hold more than 6 weeks" in joined


def test_every_branch_is_listed_and_compared_with_the_network(client):
    rows = client.get("/api/branches").json()
    assert len(rows) == 12
    assert sum(r["customers"] for r in rows) == 700
    # revenue per customer index: customer-weighted average is close to 100
    weighted = sum(r["spend_index"] * r["customers"] for r in rows) / 700
    assert 95 <= weighted <= 105
    assert {r["catchment"] for r in rows} == {"metropolitan", "student", "family", "regional"}


def test_branch_detail_mixes_add_up_and_orders_belong_to_the_branch(client):
    detail = client.get("/api/branches/1").json()
    assert abs(sum(c["share"] for c in detail["categories"]) - 1) < 1e-6
    assert abs(sum(s["share"] for s in detail["segments"]) - 1) < 1e-6
    assert len(detail["weekly_revenue"]) == 26
    assert detail["insights"]
    assert all(r["status"] != "ok" for r in detail["risks"])
    assert all(p["order_units"] >= 0 for p in detail["flyer_prep"])


def test_unknown_branch_is_a_404(client):
    assert client.get("/api/branches/999").status_code == 404
