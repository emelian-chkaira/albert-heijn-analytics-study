"""Adapter: read any catalogued table, page by page, with SQL."""

from sqlalchemy import func, inspect, select
from sqlalchemy.orm import Session

from grocery.features.dataset.domain.catalogue import BY_NAME, CATALOGUE, clamp_page
from grocery.shared.database import Base
from grocery.shared.errors import NotFoundError


class SqlDatasetQueries:
    def __init__(self, session: Session) -> None:
        self._db = session

    def _table(self, name: str):
        # Only names from the domain catalogue are accepted: no free-form SQL.
        if name not in BY_NAME or name not in Base.metadata.tables:
            raise NotFoundError(f"Unknown table: {name}")
        return Base.metadata.tables[name]

    def _count(self, table) -> int:
        """Row count; 0 when the table has not been created yet (an older database)."""
        if not inspect(self._db.connection()).has_table(table.name):
            return 0
        return self._db.scalar(select(func.count()).select_from(table)) or 0

    def _columns(self, table) -> list[dict]:
        return [
            {"name": c.name, "type": str(c.type).split("(")[0].lower(), "key": c.primary_key}
            for c in table.columns
        ]

    def tables(self) -> list[dict]:
        out = []
        for info in CATALOGUE:
            table = self._table(info.name)
            count = self._count(table)
            out.append(
                {
                    "name": info.name, "feature": info.feature, "origin": info.origin,
                    "one_row_is": info.one_row_is, "note": info.note,
                    "rows": count, "columns": self._columns(table),
                }
            )
        return out

    @staticmethod
    def _show(value):
        """Binary columns (embedding vectors) are shown as a size, not as raw bytes."""
        return f"<{len(value)} bytes>" if isinstance(value, bytes) else value

    def rows(self, table: str, page: int, size: int) -> dict:
        t = self._table(table)
        page, size = clamp_page(page, size)
        total = self._count(t)
        if total == 0:
            return {"table": table, "page": page, "size": size, "total": 0,
                    "columns": self._columns(t), "rows": []}
        order = list(t.primary_key.columns) or list(t.columns)[:1]
        result = self._db.execute(
            select(t).order_by(*order).limit(size).offset((page - 1) * size)
        )
        return {
            "table": table, "page": page, "size": size, "total": total,
            "columns": self._columns(t),
            "rows": [[self._show(v) for v in row] for row in result.all()],
        }
