"""Adapter: KPIs and pinned analyses, with current values from the warehouse."""

from datetime import UTC, datetime

import pandas as pd
from sqlalchemy import Engine, func, inspect, select
from sqlalchemy.orm import Session

from grocery.features.kpis.domain.status import starting_target, status
from grocery.features.kpis.infrastructure.monthly import monthly
from grocery.features.kpis.infrastructure.orm import KpiRow, PinRow
from grocery.features.warehouse.infrastructure import metrics
from grocery.features.warehouse.infrastructure.store import DatasetStore
from grocery.shared.database import UserBase
from grocery.shared.errors import InvalidRequestError, NotFoundError

MAX_ITEMS = 40
DEFAULTS = (
    ("Monthly revenue", "revenue", "up"),
    ("Gross margin %", "margin_pct", "up"),
    ("Average basket value", "basket_value", "up"),
    ("Active customers", "active_customers", "up"),
    ("Baskets per month", "baskets", "up"),
    ("Promotion share of revenue", "promo_share", "down"),
)


def prepare_user_tables(engine: Engine, store: DatasetStore) -> None:
    """Create the user tables; on first creation add starting KPIs."""
    is_new = not inspect(engine).has_table(KpiRow.__tablename__)
    UserBase.metadata.create_all(engine)
    if not is_new:
        return
    with Session(engine) as session:
        for name, metric, direction in DEFAULTS:
            history = monthly(store, metric)["value"].tail(12).tolist()
            if history:
                session.add(KpiRow(name=name, metric=metric, direction=direction,
                                   target=starting_target(history, direction)))
        session.commit()


class SqlKpiBoard:
    def __init__(self, session: Session, store: DatasetStore) -> None:
        self._session = session
        self._store = store

    def _describe(self, row: KpiRow) -> dict:
        measure = metrics.metric(row.metric)
        values = monthly(self._store, row.metric, row.category, row.branch)
        series = dict(zip(values["month"], values["value"], strict=True))
        latest = values["month"].iloc[-1] if len(values) else None
        actual = None if latest is None else float(series[latest])
        previous = year_ago = None
        if latest:
            period = pd.Period(latest, "M")
            previous = series.get(str(period - 1))
            year_ago = series.get(str(period - 12))

        def change(base):
            return None if not base or actual is None else round((actual / base - 1) * 100, 1)

        return {
            "id": row.id, "name": row.name, "metric": row.metric, "label": measure.label,
            "unit": measure.unit, "target": row.target, "direction": row.direction,
            "category": row.category, "branch": row.branch, "month": latest, "actual": actual,
            "vs_previous_month_pct": change(previous), "vs_last_year_pct": change(year_ago),
            "status": status(actual, row.target, row.direction),
            "trend": [{"month": m, "value": float(v)}
                      for m, v in zip(values["month"], values["value"], strict=True)][-12:],
        }

    def kpis(self) -> list[dict]:
        rows = self._session.scalars(select(KpiRow).order_by(KpiRow.id)).all()
        return [self._describe(r) for r in rows]

    def _check_room(self, table) -> None:
        if self._session.scalar(select(func.count()).select_from(table)) >= MAX_ITEMS:
            raise InvalidRequestError(f"The limit of {MAX_ITEMS} is reached; delete one first")

    def add_kpi(self, name, metric, target, direction, category, branch) -> dict:
        metrics.metric(metric)  # raises for an unknown measure
        self._check_room(KpiRow)
        if monthly(self._store, metric, category, branch).empty:
            raise InvalidRequestError("No sales match these filters")
        row = KpiRow(name=name, metric=metric, target=target, direction=direction,
                     category=category or None, branch=branch or None)
        self._session.add(row)
        self._session.commit()
        return self._describe(row)

    def _delete(self, table, item_id: int, what: str) -> None:
        row = self._session.get(table, item_id)
        if row is None:
            raise NotFoundError(f"No such {what}")
        self._session.delete(row)
        self._session.commit()

    def delete_kpi(self, kpi_id: int) -> None:
        self._delete(KpiRow, kpi_id, "KPI")

    @staticmethod
    def _pin(row: PinRow) -> dict:
        return {"id": row.id, "title": row.title, "dataset": row.dataset,
                "analysis": row.analysis, "inputs": row.inputs}

    def pins(self) -> list[dict]:
        return [self._pin(r) for r in self._session.scalars(select(PinRow).order_by(PinRow.id))]

    def add_pin(self, title: str, dataset: str, analysis: str, inputs: dict) -> dict:
        self._check_room(PinRow)
        row = PinRow(title=title, dataset=dataset, analysis=analysis, inputs=inputs,
                     created_at=datetime.now(UTC))
        self._session.add(row)
        self._session.commit()
        return self._pin(row)

    def delete_pin(self, pin_id: int) -> None:
        self._delete(PinRow, pin_id, "pin")
