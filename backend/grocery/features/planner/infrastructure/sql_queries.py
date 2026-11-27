"""Adapter: read what the planner needs, and keep saved and published plans."""

from datetime import date

import pandas as pd
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from grocery.features.catalog.infrastructure.orm import ProductRow
from grocery.features.forecasting.infrastructure.orm import InventoryRiskRow
from grocery.features.planner.application.ports import PlannerInputs
from grocery.features.planner.infrastructure.orm import (
    PlannerDemandRow,
    PublishedFlyerRow,
    SavedPlanRow,
)
from grocery.features.sales.infrastructure.orm import PromoRow, WeeklySalesRow
from grocery.shared.errors import NotFoundError, NotReadyError
from grocery.shared.reports import load_report

MAX_SAVED = 20


class SqlPlannerData:
    def __init__(self, session: Session) -> None:
        self._db = session

    def _frame(self, query) -> pd.DataFrame:
        result = self._db.execute(query)
        return pd.DataFrame(result.all(), columns=list(result.keys()))

    def _products(self) -> pd.DataFrame:
        p = ProductRow
        return self._frame(select(p.id, p.name, p.category, p.base_price, p.unit_cost))

    def inputs(self) -> PlannerInputs:
        d, r, promo = PlannerDemandRow, InventoryRiskRow, PromoRow
        demand = self._frame(
            select(d.week_start, d.product_id, d.discount, d.units, d.high_units)
        )
        if demand.empty:
            raise NotReadyError("The planner has no forecast yet. Run the pipeline.")
        return PlannerInputs(
            demand=demand,
            products=self._products(),
            risks=self._frame(select(r.product_id, r.stock_on_hand, r.forecast_4w, r.status)),
            promotions=self._frame(select(promo.product_id, promo.week_start, promo.discount)),
            accuracy=load_report(self._db, "planner")["accuracy"],
        )

    def weekly_sales(self) -> tuple[pd.DataFrame, pd.DataFrame]:
        w = WeeklySalesRow
        sales = self._frame(
            select(
                w.week_start, w.product_id,
                func.sum(w.units).label("units"), func.max(w.discount).label("discount"),
            ).group_by(w.week_start, w.product_id)
        )  # fmt: skip
        return sales, self._products()


class SqlFlyerBoard:
    def __init__(self, session: Session) -> None:
        self._db = session

    @staticmethod
    def _out(row: PublishedFlyerRow) -> dict:
        return {"week_start": row.week_start, "items": row.items, "published_at": row.published_at}

    def next_week(self) -> date:
        week = self._db.scalar(select(func.min(PlannerDemandRow.week_start)))
        if week is None:
            raise NotReadyError("The planner has no forecast yet. Run the pipeline.")
        return week

    def get(self, week: date) -> dict | None:
        row = self._db.get(PublishedFlyerRow, week)
        return self._out(row) if row else None

    def put(self, week: date, items: list[dict]) -> dict:
        self.remove(week)
        row = PublishedFlyerRow(week_start=week, items=items)
        self._db.add(row)
        self._db.commit()
        self._db.refresh(row)
        return self._out(row)

    def remove(self, week: date) -> None:
        row = self._db.get(PublishedFlyerRow, week)
        if row:
            self._db.delete(row)
            self._db.commit()


class SqlPlanArchive:
    def __init__(self, session: Session) -> None:
        self._db = session

    @staticmethod
    def _out(row: SavedPlanRow) -> dict:
        return {
            "id": row.id, "name": row.name, "settings": row.settings, "totals": row.totals,
            "created_at": row.created_at,
        }  # fmt: skip

    def list(self) -> list[dict]:
        query = select(SavedPlanRow).order_by(SavedPlanRow.id.desc())
        return [self._out(r) for r in self._db.scalars(query)]

    def add(self, name: str, settings: dict, totals: dict) -> dict:
        row = SavedPlanRow(name=name, settings=settings, totals=totals)
        self._db.add(row)
        self._db.commit()
        self._db.refresh(row)
        for old in list(self._db.scalars(
            select(SavedPlanRow).order_by(SavedPlanRow.id.desc()).offset(MAX_SAVED)
        )):
            self._db.delete(old)
        self._db.commit()
        return self._out(row)

    def remove(self, plan_id: int) -> None:
        row = self._db.get(SavedPlanRow, plan_id)
        if not row:
            raise NotFoundError(f"No saved plan {plan_id}")
        self._db.delete(row)
        self._db.commit()
