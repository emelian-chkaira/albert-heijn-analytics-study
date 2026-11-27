"""Adapter: sales history read from the receipt-lines dataset."""

import pandas as pd

from grocery.features.warehouse.infrastructure import metrics
from grocery.features.warehouse.infrastructure.store import DatasetStore
from grocery.shared.errors import InvalidRequestError


class WarehouseSalesHistory:
    def __init__(self, store: DatasetStore) -> None:
        self._store = store

    def daily(self, metric: str, filters: dict[str, str | None]) -> pd.DataFrame:
        measure = metrics.metric(metric)
        where, params = metrics.where(filters)
        with self._store.open("sales_lines") as db:
            frame = db.fetch(
                f"SELECT date, ({measure.sql})::DOUBLE AS value FROM data {where} "
                "GROUP BY date ORDER BY date",
                params,
            )
        if frame.empty:
            raise InvalidRequestError("No sales match these filters")
        return frame

    def quarterly(self, metric: str, split: str | None) -> pd.DataFrame:
        measure = metrics.metric(metric)
        if split and split not in metrics.DIMENSIONS:
            raise InvalidRequestError(f"Cannot split by '{split}'")
        group = f"CAST({split} AS VARCHAR)" if split else "'All'"
        with self._store.open("sales_lines") as db:
            return db.fetch(
                "SELECT year(date) || 'Q' || quarter(date) AS quarter, "
                f'{group} AS "group", ({measure.sql})::DOUBLE AS value '
                "FROM data GROUP BY 1, 2 ORDER BY 1, 2"
            )

    def span(self) -> tuple[pd.Timestamp, pd.Timestamp]:
        with self._store.open("sales_lines") as db:
            row = db.fetch("SELECT min(date) AS lo, max(date) AS hi FROM data").iloc[0]
        return pd.Timestamp(row["lo"]), pd.Timestamp(row["hi"])

    def describe(self, metric: str) -> dict:
        m = metrics.metric(metric)
        return {"label": m.label, "unit": m.unit, "additive": m.additive}

    def options(self) -> dict:
        with self._store.open("sales_lines") as db:
            def distinct(column: str) -> list[str]:
                rows = db.fetch(f"SELECT DISTINCT CAST({column} AS VARCHAR) AS v FROM data "
                                "ORDER BY 1")
                return [str(v) for v in rows["v"]]

            return {
                "metrics": [
                    {"key": m.key, "label": m.label, "unit": m.unit, "additive": m.additive}
                    for m in metrics.METRICS.values()
                ],
                "categories": distinct("category"),
                "branches": distinct("branch"),
                "splits": ["category", "branch", "catchment", "tier"],
            }
