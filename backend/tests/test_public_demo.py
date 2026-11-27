"""The public copy must not let a visitor change anything."""

import pytest
from fastapi.testclient import TestClient

from grocery.api.app import create_app
from grocery.shared.config import get_settings


@pytest.fixture
def public(client, monkeypatch, tmp_path):
    (tmp_path / "index.html").write_text("<title>app</title>")
    (tmp_path / "assets").mkdir()
    (tmp_path / "assets" / "main.js").write_text("// built")
    (tmp_path.parent / "secret.txt").write_text("not for visitors")
    monkeypatch.setenv("PUBLIC_DEMO", "true")
    monkeypatch.setenv("FRONTEND_DIR", str(tmp_path))
    get_settings.cache_clear()
    yield TestClient(create_app())
    monkeypatch.undo()
    get_settings.cache_clear()


def test_reading_and_calculating_work(public):
    assert public.get("/api/mode").json()["public_demo"] is True
    assert public.get("/api/meta").status_code == 200
    body = {"baseline": 0.1, "lift": 0.2, "alpha": 0.05, "power": 0.8}
    assert public.post("/api/experiments/size", json=body).status_code == 200


def test_every_change_is_refused(public):
    """Checked against the real route list, so a new endpoint cannot slip through unnoticed."""
    paths = public.app.openapi()["paths"]
    allowed = set()
    for path, methods in paths.items():
        for method in set(methods) - {"get"}:
            url = path.replace("{dataset_id}", "1").replace("{", "").replace("}", "")
            if public.request(method.upper(), url, json={}).status_code != 403:
                allowed.add(f"{method.upper()} {path}")
    assert allowed == {
        "POST /api/forecast/what-if", "POST /api/data/query", "POST /api/data/export",
        "POST /api/lab/analyses/{key}", "POST /api/analyst/ask", "POST /api/planner/plan",
        "POST /api/experiments/size", "POST /api/experiments/simulate",
    }


def test_the_server_also_serves_the_pages(public):
    assert "<title>app</title>" in public.get("/").text
    assert "<title>app</title>" in public.get("/planner").text
    assert "immutable" in public.get("/assets/main.js").headers["cache-control"]
    assert public.get("/api/nothing").status_code == 404
    assert "not for visitors" not in public.get("/%2e%2e/secret.txt").text


def test_a_normal_copy_is_not_restricted(client):
    assert client.get("/api/mode").json() == {"public_demo": False, "document_search": True}


def test_a_small_server_can_leave_search_off_and_cap_queries(public, monkeypatch):
    monkeypatch.setenv("DOCUMENT_SEARCH", "false")
    monkeypatch.setenv("QUERY_MEMORY_LIMIT", "96MB")
    monkeypatch.setenv("QUERY_THREADS", "1")
    get_settings.cache_clear()
    small = TestClient(create_app())
    assert small.get("/api/mode").json()["document_search"] is False
    assert small.get("/api/assistant/search?q=forecast").status_code == 503
    body = {"dataset": "sales_lines", "sql": "SELECT count(*) AS n FROM data"}
    assert small.post("/api/data/query", json=body).status_code == 200
