"""Adapter: browse, query, upload and download the analysis datasets."""

import json
import secrets
from datetime import UTC, datetime
from pathlib import Path

from grocery.features.warehouse.domain.datasets import BUILTIN
from grocery.features.warehouse.infrastructure.ingestion import ingest
from grocery.features.warehouse.infrastructure.profiling import profile
from grocery.features.warehouse.infrastructure.store import UPLOAD_PREFIX, DatasetStore
from grocery.shared.artifacts import records
from grocery.shared.errors import InvalidRequestError

FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r")
EXPORT_ROWS = 100_000


def safe_csv(frame) -> str:
    """CSV with text cells neutralised so a spreadsheet does not run them as formulas."""
    def clean(value):
        if isinstance(value, str) and value.startswith(FORMULA_PREFIXES):
            return f"'{value}"
        return value

    out = frame.map(clean)
    out.columns = [clean(str(c)) for c in out.columns]
    return out.to_csv(index=False)


class FileDataQueries:
    def __init__(self, store: DatasetStore, max_rows: int = 2_000_000) -> None:
        self._store = store
        self._max_rows = max_rows

    def datasets(self) -> list[dict]:
        found = []
        for spec in BUILTIN:
            if spec.key not in self._store.builtin_files():
                continue
            with self._store.open(spec.key) as db:
                rows = int(db.fetch("SELECT count(*) AS n FROM data")["n"][0])
                found.append({
                    "key": spec.key, "title": spec.title, "one_row_is": spec.one_row_is,
                    "note": spec.note, "uploaded": False, "rows": rows,
                    "columns": [{"name": n, "kind": k} for n, k in db.schema.items()],
                })
        for upload in self._store.uploads():
            with self._store.open(upload["key"]) as db:
                found.append({
                    "key": upload["key"], "title": upload["title"], "one_row_is": "a row",
                    "note": "; ".join(upload["log"]) or "No cleaning was needed.",
                    "uploaded": True, "rows": upload["rows"],
                    "columns": [{"name": n, "kind": k} for n, k in db.schema.items()],
                })
        return found

    def rows(self, key: str, page: int, size: int) -> dict:
        with self._store.open(key) as db:
            total = int(db.fetch("SELECT count(*) AS n FROM data")["n"][0])
            frame = db.fetch("SELECT * FROM data LIMIT ? OFFSET ?", [size, (page - 1) * size])
        return {"columns": list(frame.columns), "rows": records(frame), "total": total}

    def profile(self, key: str) -> dict:
        with self._store.open(key) as db:
            return profile(db)

    def query(self, key: str, sql: str) -> dict:
        with self._store.open(key, timeout_s=30) as db:
            frame = db.query(sql, limit=db.max_rows + 1)
            cut = len(frame) > db.max_rows
            frame = frame.head(db.max_rows)
        return {"columns": list(frame.columns), "rows": records(frame), "truncated": cut}

    def export_csv(self, key: str, sql: str) -> str:
        with self._store.open(key, timeout_s=60) as db:
            return safe_csv(db.query(sql, limit=EXPORT_ROWS))

    def upload(self, filename: str, path: Path) -> dict:
        key = UPLOAD_PREFIX + secrets.token_hex(6)
        self._store.uploads_dir.mkdir(parents=True, exist_ok=True)
        parquet, meta = self._store.upload_paths(key)
        try:
            rows, log = ingest(path, filename, parquet, self._max_rows)
        except InvalidRequestError:
            parquet.unlink(missing_ok=True)
            raise
        info = {
            "key": key, "title": Path(filename).name[:80], "rows": rows, "log": log,
            "created_at": datetime.now(UTC).isoformat(timespec="seconds"),
        }
        meta.write_text(json.dumps(info))
        return info

    def delete(self, key: str) -> None:
        self._store.delete_upload(key)
