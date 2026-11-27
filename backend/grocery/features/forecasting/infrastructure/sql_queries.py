"""Adapter: answer forecast questions with SQL."""

from datetime import timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from grocery.features.catalog.infrastructure.orm import ProductRow, StoreRow
from grocery.features.forecasting.infrastructure.orm import (
    ForecastMetricRow,
    ForecastRow,
    InventoryRiskRow,
)
from grocery.features.sales.infrastructure.orm import WeeklySalesRow
from grocery.shared.errors import NotFoundError
from grocery.shared.reports import load_report


class SqlForecastQueries:
    def __init__(self, session: Session) -> None:
        self._db = session

    @staticmethod
    def _filter(table, store_id, product_id, category) -> list:
        """WHERE conditions shared by the history and forecast queries."""
        conditions = []
        if store_id:
            conditions.append(table.store_id == store_id)
        if product_id:
            conditions.append(table.product_id == product_id)
        elif category:
            in_category = select(ProductRow.id).where(ProductRow.category == category)
            conditions.append(table.product_id.in_(in_category))
        return conditions

    def series(self, store_id, product_id, category, weeks) -> dict:
        db, ws, fc = self._db, WeeklySalesRow, ForecastRow
        last = db.scalar(select(func.max(ws.week_start)))
        history = db.execute(
            select(ws.week_start, func.sum(ws.units), func.sum(ws.revenue), func.max(ws.discount))
            .where(
                ws.week_start > last - timedelta(weeks=weeks),
                *self._filter(ws, store_id, product_id, category),
            )
            .group_by(ws.week_start)
            .order_by(ws.week_start)
        ).all()
        if not history:
            raise NotFoundError("No sales match these filters")
        forecast = db.execute(
            select(
                fc.week_start, func.sum(fc.p10), func.sum(fc.p50), func.sum(fc.p90), func.count()
            )
            .where(*self._filter(fc, store_id, product_id, category))
            .group_by(fc.week_start)
            .order_by(fc.week_start)
        ).all()
        return {
            "history": [
                {"week_start": w, "units": u, "revenue": r, "promo": bool(product_id) and d > 0}
                for w, u, r, d in history
            ],
            "forecast": [
                {"week_start": w, "p10": lo, "p50": mid, "p90": hi}
                for w, lo, mid, hi, _ in forecast
            ],
            "series_count": forecast[0][4] if forecast else 0,
        }

    def risks(self, store_id, status) -> list[dict]:
        r = InventoryRiskRow
        query = (
            select(r, StoreRow.name, ProductRow.name, ProductRow.category)
            .join(StoreRow, StoreRow.id == r.store_id)
            .join(ProductRow, ProductRow.id == r.product_id)
            .order_by(r.weeks_of_cover)
        )
        if store_id:
            query = query.where(r.store_id == store_id)
        if status:
            query = query.where(r.status == status)
        return [
            {
                "store_id": risk.store_id, "store": store, "product_id": risk.product_id,
                "product": product, "category": category, "stock_on_hand": risk.stock_on_hand,
                "forecast_4w": risk.forecast_4w, "weeks_of_cover": risk.weeks_of_cover,
                "status": risk.status,
            }
            for risk, store, product, category in self._db.execute(query).all()
        ]  # fmt: skip

    def metrics(self) -> dict:
        m = ForecastMetricRow
        return {
            "metrics": self._db.scalars(select(m).order_by(m.horizon, m.wape)).all(),
            "report": load_report(self._db, "forecast"),
        }

    def product_price(self, store_id: int, product_id: int) -> float:
        product = self._db.get(ProductRow, product_id)
        if product is None or self._db.get(StoreRow, store_id) is None:
            raise NotFoundError("Unknown store or product")
        return product.base_price
