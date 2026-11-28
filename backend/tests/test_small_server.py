"""On the hosted server the program's own folder is read-only."""

import duckdb

from grocery.features.warehouse.infrastructure.store import DatasetStore


def test_a_query_too_big_for_memory_works_from_a_read_only_folder(tmp_path, monkeypatch):
    store = DatasetStore(tmp_path / "artifacts", memory_limit="40MB", threads=1)
    store.uploads_dir.mkdir(parents=True)
    target = store.uploads_dir / "upload_big.parquet"
    duckdb.sql(
        "COPY (SELECT range AS n, 'product-' || (range % 99991) AS name FROM range(2000000)) "
        f"TO '{target}' (FORMAT parquet)"
    )
    (store.uploads_dir / "upload_big.json").write_text(
        '{"key": "upload_big", "created_at": "2026-01-01"}'
    )
    locked = tmp_path / "program"
    locked.mkdir()
    locked.chmod(0o500)
    monkeypatch.chdir(locked)

    with store.open("upload_big") as db:
        top = db.query("SELECT * FROM data ORDER BY name DESC, n DESC", limit=5)

    assert len(top) == 5
