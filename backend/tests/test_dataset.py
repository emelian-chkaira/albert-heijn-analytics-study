"""The dataset browser: every table is catalogued and the API cannot read anything else."""

from grocery.features.dataset.domain.catalogue import CATALOGUE, MAX_PAGE_SIZE, clamp_page
from grocery.shared.database import Base


def test_every_database_table_has_an_origin_label():
    import grocery.api.app  # noqa: F401  (loads every table definition)

    assert {t.name for t in CATALOGUE} == set(Base.metadata.tables)


def test_page_requests_are_kept_inside_limits():
    assert clamp_page(0, 10_000) == (1, MAX_PAGE_SIZE)
    assert clamp_page(3, 0) == (3, 1)


def test_tables_are_listed_with_counts_and_columns(client):
    tables = client.get("/api/dataset").json()
    assert len(tables) == len(CATALOGUE)
    stores = next(t for t in tables if t["name"] == "stores")
    assert stores["origin"] == "real" and stores["rows"] > 0
    assert any(c["name"] == "catchment" for c in stores["columns"])


def test_rows_come_in_pages_and_match_the_columns(client):
    page = client.get("/api/dataset/transactions?page=2&size=5").json()
    assert page["page"] == 2 and len(page["rows"]) == 5
    assert all(len(r) == len(page["columns"]) for r in page["rows"])
    assert page["total"] > 5


def test_an_unknown_table_is_a_404_and_nothing_else_can_be_read(client):
    assert client.get("/api/dataset/sqlite_master").status_code == 404
    assert client.get("/api/dataset/users;drop%20table%20stores").status_code == 404
