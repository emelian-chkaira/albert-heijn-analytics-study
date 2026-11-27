"""Monthly values of a measure, complete months only."""

import pandas as pd

from grocery.features.warehouse.infrastructure import metrics
from grocery.features.warehouse.infrastructure.store import DatasetStore


def monthly(store: DatasetStore, metric: str, category: str | None = None,
            branch: str | None = None) -> pd.DataFrame:
    """Columns month (2026-10) and value."""
    measure = metrics.metric(metric)
    where, params = metrics.where({"category": category, "branch": branch})
    with store.open("sales_lines") as db:
        frame = db.fetch(
            f"SELECT date_trunc('month', date) AS month, ({measure.sql})::DOUBLE AS value "
            f"FROM data {where} GROUP BY 1 ORDER BY 1",
            params,
        )
        span = db.fetch("SELECT min(date) AS lo, max(date) AS hi FROM data").iloc[0]
    if frame.empty:
        return pd.DataFrame(columns=["month", "value"])
    month = pd.to_datetime(frame["month"])
    first, last = pd.Timestamp(span["lo"]), pd.Timestamp(span["hi"])
    complete = (month >= first.normalize()) & (month + pd.offsets.MonthEnd(0) <= last)
    return pd.DataFrame({"month": month.dt.strftime("%Y-%m"), "value": frame["value"]})[
        complete.to_numpy()
    ].reset_index(drop=True)
