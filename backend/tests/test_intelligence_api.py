"""The business-intelligence endpoints, over a freshly built small database."""

import io

import pytest


@pytest.fixture(scope="module")
def specs(client):
    return client.get("/api/lab/analyses").json()


def test_datasets_are_built_without_hidden_labels(client):
    datasets = {d["key"]: d for d in client.get("/api/data/datasets").json()}
    assert set(datasets) == {"sales_lines", "baskets", "weekly_product", "customers"}
    for dataset in datasets.values():
        assert dataset["rows"] > 0
        assert "true_archetype" not in {c["name"] for c in dataset["columns"]}


def test_marts_agree_with_the_receipts(client, pipeline_run):
    total = client.post("/api/data/query", json={
        "dataset": "sales_lines", "sql": "SELECT count(*) AS n FROM data"}).json()["rows"][0]["n"]
    assert total == pipeline_run["reports"]["run"]["transaction_lines"]
    sums = [client.post("/api/data/query", json={
        "dataset": name, "sql": "SELECT sum(revenue) AS r FROM data"}).json()["rows"][0]["r"]
        for name in ("sales_lines", "baskets", "weekly_product")]
    assert sums[0] == pytest.approx(sums[1], rel=1e-6)
    assert sums[0] == pytest.approx(sums[2], rel=1e-3)


@pytest.mark.parametrize("sql", [
    "DELETE FROM data",
    "SELECT 1; SELECT 2",
    "SELECT * FROM read_csv('/etc/passwd')",
    "COPY data TO 'x.csv'",
    "SET enable_external_access = true",
])
def test_sql_sandbox_refuses(client, sql):
    response = client.post("/api/data/query", json={"dataset": "sales_lines", "sql": sql})
    assert response.status_code == 400


def test_profile_rows_and_export(client):
    assert client.get("/api/data/datasets/customers/profile").json()["rows"] > 0
    page = client.get("/api/data/datasets/baskets/rows", params={"size": 5}).json()
    assert len(page["rows"]) == 5 and page["total"] > 5
    export = client.post("/api/data/export", json={
        "dataset": "baskets", "sql": "SELECT '=1+1' AS x"})
    assert "'=1+1" in export.text
    assert client.get("/api/data/datasets/nope/rows").status_code == 404


def test_upload_query_and_delete(client):
    body = io.BytesIO(b"Product,Amount,Code\nMelk,1.2,007\nBrood,2.0,010\nMelk,1.2,007\n")
    created = client.post("/api/data/upload", files={"file": ("mine.csv", body, "text/csv")})
    assert created.status_code == 201
    key = created.json()["key"]
    rows = client.get(f"/api/data/datasets/{key}/rows").json()["rows"]
    assert rows[0]["code"] == "007" and rows[0]["amount"] == 1.2
    assert client.delete(f"/api/data/datasets/{key}").status_code == 204
    assert client.get(f"/api/data/datasets/{key}/rows").status_code == 404
    bad = client.post("/api/data/upload", files={"file": ("x.exe", io.BytesIO(b"x"), "a/b")})
    assert bad.status_code == 400


def test_every_analysis_runs_on_its_example(client, specs):
    assert len(specs) >= 18
    failures = []
    for spec in specs:
        response = client.post(f"/api/lab/analyses/{spec['key']}",
                               json={"dataset": spec["dataset"], "inputs": spec["example"]})
        if response.status_code != 200:
            # 70 weeks of test data is too short for a yearly decomposition.
            if spec["key"] != "decomposition":
                failures.append((spec["key"], response.json()))
            continue
        assert response.json()["summary"] and response.json()["artifacts"], spec["key"]
    assert not failures


def test_leaking_predictor_is_refused(client):
    response = client.post("/api/lab/analyses/classification", json={
        "dataset": "customers",
        "inputs": {"target_column": "lapsed", "predictor_columns": ["segment", "visits"]}})
    assert response.status_code == 400 and "segment" in response.json()["detail"]


def test_forecast_compares_models(client):
    data = client.get("/api/outlook/forecast", params={"metric": "revenue", "horizon": 6}).json()
    assert len(data["forecast"]) == 6 and len(data["leaderboard"]) >= 5
    first = data["forecast"][0]
    assert first["low_95"] <= first["low_80"] <= first["value"] <= first["high_80"]
    assert first["period"] > data["history"][-1]["period"]
    ratio = client.get("/api/outlook/forecast", params={"metric": "margin_pct"})
    assert ratio.status_code == 400
    options = client.get("/api/outlook/options").json()
    one = client.get("/api/outlook/forecast", params={
        "category": options["categories"][0], "horizon": 4}).json()
    assert 0 < one["total"] < data["total"]


def test_quarters_only_compare_complete_quarters(client):
    data = client.get("/api/outlook/quarters", params={"split": "category"}).json()
    partial = [q for q in data["quarters"] if not q["complete"]]
    assert partial and all(q["qoq_pct"] is None for q in partial)
    assert any(q["qoq_pct"] is not None for q in data["quarters"])
    assert data["groups"] and data["projection"]
    for p in data["projection"]:
        assert p["low"] <= p["expected"] <= p["high"]


def test_kpis_and_pins(client):
    kpis = client.get("/api/kpis").json()
    assert len(kpis) >= 6 and all(k["actual"] is not None for k in kpis)
    created = client.post("/api/kpis", json={
        "name": "Produce revenue", "metric": "revenue", "target": 1, "category": "Produce"})
    assert created.status_code == 201 and created.json()["status"] == "on_track"
    assert client.delete(f"/api/kpis/{created.json()['id']}").status_code == 204
    assert client.post("/api/kpis", json={
        "name": "x", "metric": "nope", "target": 1}).status_code == 400
    pin = client.post("/api/pins", json={
        "title": "ABC", "dataset": "weekly_product", "analysis": "abc_xyz"}).json()
    assert [p["id"] for p in client.get("/api/pins").json()] == [pin["id"]]
    assert client.delete(f"/api/pins/{pin['id']}").status_code == 204


@pytest.mark.parametrize(("question", "tool"), [
    ("How was our quarterly performance?", "quarterly_review"),
    ("Forecast revenue for next month", "forecast_measure"),
    ("Which customers will churn?", "classification"),
    ("How price sensitive are categories?", "price_elasticity"),
    ("Why did revenue change?", "explain_change"),
    ("Revenue by category", "create_chart"),
    ("How are we doing against targets?", "kpi_status"),
])
def test_offline_analyst(client, question, tool):
    data = client.post("/api/analyst/ask", json={"question": question}).json()
    assert data["mode"] == "offline" and data["steps"] == [tool]
    assert data["answer"] and "could not" not in data["answer"]


def test_briefing_is_a_pdf(client):
    response = client.get("/api/briefing.pdf")
    assert response.status_code == 200 and response.content.startswith(b"%PDF")
