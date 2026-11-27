import pytest


@pytest.fixture(scope="module")
def meta(client):
    return client.get("/api/meta").json()


def test_health(client):
    assert client.get("/api/health").json() == {"status": "ok"}


def test_meta_describes_real_stores_and_products(meta):
    assert len(meta["stores"]) == 12
    assert all(s["name"].startswith("Albert Heijn") for s in meta["stores"])
    assert len(meta["products"]) >= 45
    assert "Plant-based" in meta["categories"]
    assert meta["customers"] == 700
    assert all(len(p["barcode"]) >= 8 for p in meta["products"])


def test_overview(client):
    data = client.get("/api/overview").json()
    assert data["revenue_4w"] > 0
    assert data["model_wape"] < data["naive_wape"]
    assert len(data["weekly_revenue"]) == 26


def test_series_all_and_filtered(client, meta):
    series_total = len(meta["stores"]) * len(meta["products"])
    everything = client.get("/api/forecast/series").json()
    one = client.get("/api/forecast/series", params={"store_id": 1, "product_id": 1}).json()
    assert len(everything["history"]) == 52 and len(everything["forecast"]) == 4
    assert everything["series_count"] == series_total and one["series_count"] == 1
    assert one["history"][-1]["units"] <= everything["history"][-1]["units"]
    # The forecast starts the week after the last week of history.
    assert one["forecast"][0]["week_start"] > one["history"][-1]["week_start"]


def test_series_by_category_is_between_product_and_total(client, meta):
    in_category = sum(p["category"] == "Pantry" for p in meta["products"])
    total = client.get("/api/forecast/series").json()["forecast"][0]["p50"]
    pantry = client.get("/api/forecast/series", params={"category": "Pantry"}).json()
    assert pantry["series_count"] == len(meta["stores"]) * in_category
    assert 0 < pantry["forecast"][0]["p50"] < total


def test_series_unknown_product_is_404(client):
    response = client.get("/api/forecast/series", params={"product_id": 999})
    assert response.status_code == 404
    assert response.json()["detail"] == "No sales match these filters"


def test_risks_filter(client, meta):
    rows = client.get("/api/forecast/risks", params={"store_id": 2}).json()
    assert len(rows) == len(meta["products"]) and {r["store_id"] for r in rows} == {2}
    covers = [r["weeks_of_cover"] for r in rows]
    assert covers == sorted(covers)  # most urgent first
    assert client.get("/api/forecast/risks", params={"status": "nonsense"}).status_code == 422


def test_metrics(client):
    data = client.get("/api/forecast/metrics").json()
    assert {m["model"] for m in data["metrics"]} >= {"model", "naive_last_week"}
    assert 0 < data["report"]["interval_coverage"] <= 1


def test_what_if_promotion_increases_demand(client):
    body = {"store_id": 1, "product_id": 1, "discount": 0.25}
    data = client.post("/api/forecast/what-if", json=body).json()
    assert len(data["points"]) == 4
    assert data["scenario_units"] > data["baseline_units"]


def test_what_if_validation(client):
    too_deep = {"store_id": 1, "product_id": 1, "discount": 0.9}
    assert client.post("/api/forecast/what-if", json=too_deep).status_code == 422
    unknown = {"store_id": 1, "product_id": 999, "discount": 0.1}
    assert client.post("/api/forecast/what-if", json=unknown).status_code == 404


def test_segments(client):
    segments = client.get("/api/segments").json()
    assert 3 <= len(segments) <= 8
    assert sum(s["size"] for s in segments) == 700
    assert all(s["profile"]["category_share"] for s in segments)
    assert len(client.get("/api/segments/scatter").json()) == 700
    assert client.get("/api/segments/report").json()["chosen_k"] == len(segments)


def test_customer_list_paging_and_filters(client):
    first = client.get("/api/customers", params={"limit": 10}).json()
    second = client.get("/api/customers", params={"limit": 10, "offset": 10}).json()
    assert first["total"] == 700 and len(first["items"]) == 10
    assert {c["id"] for c in first["items"]}.isdisjoint(c["id"] for c in second["items"])
    filtered = client.get("/api/customers", params={"segment_id": 1}).json()
    assert {c["segment_id"] for c in filtered["items"]} == {1}
    lapsing = client.get("/api/customers", params={"lapsing": True, "limit": 100}).json()
    assert all(c["recency_weeks"] >= 3 for c in lapsing["items"])


def test_customer_detail(client):
    customer_id = client.get("/api/customers", params={"limit": 1}).json()["items"][0]["id"]
    data = client.get(f"/api/customers/{customer_id}").json()
    assert len(data["weekly_spend_series"]) == 26
    assert 1 <= len(data["offers"]) <= 3
    assert abs(sum(data["category_shares"].values()) - 1) < 0.01
    assert all(o["offer_price"] < o["base_price"] for o in data["offers"])
    assert client.get("/api/customers/999999").status_code == 404


def test_offers_summary(client):
    data = client.get("/api/offers/summary").json()
    assert data["customers_with_offers"] > 0
    assert data["evaluation"]["hit_rate_model"] >= 0
    assert sum(t["offers"] for t in data["by_type"]) > 0
