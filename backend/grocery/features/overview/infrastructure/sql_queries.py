"""Adapter: compute the headline numbers with SQL."""

from datetime import timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from grocery.features.forecasting.infrastructure.orm import (
    ForecastMetricRow,
    ForecastRow,
    InventoryRiskRow,
)
from grocery.features.offers.infrastructure.orm import OfferRow
from grocery.features.sales.infrastructure.orm import CustomerRow, TransactionRow, WeeklySalesRow
from grocery.features.segmentation.infrastructure.orm import SegmentRow


class SqlOverviewQueries:
    def __init__(self, session: Session) -> None:
        self._db = session

    def overview(self) -> dict:
        db, ws = self._db, WeeklySalesRow
        last = db.scalar(select(func.max(ws.week_start)))
        recent_start = last - timedelta(weeks=3)  # the last four weeks, inclusive
        prev_start = last - timedelta(weeks=7)

        def revenue_and_units(start, end):
            return db.execute(
                select(func.sum(ws.revenue), func.sum(ws.units)).where(
                    ws.week_start.between(start, end)
                )
            ).one()

        revenue, units = revenue_and_units(recent_start, last)
        prev_revenue, _ = revenue_and_units(prev_start, recent_start - timedelta(weeks=1))

        fm, risk = ForecastMetricRow, InventoryRiskRow
        wape = dict(db.execute(select(fm.model, fm.wape).where(fm.horizon == 0)).all())
        risks = dict(db.execute(select(risk.status, func.count()).group_by(risk.status)).all())
        weekly = db.execute(
            select(ws.week_start, func.sum(ws.revenue))
            .where(ws.week_start > last - timedelta(weeks=26))
            .group_by(ws.week_start)
            .order_by(ws.week_start)
        ).all()

        def count(table) -> int:
            return db.scalar(select(func.count()).select_from(table))

        return {
            "last_week": last,
            "revenue_4w": revenue,
            "revenue_prev_4w": prev_revenue,
            "units_4w": units,
            "active_customers_4w": db.scalar(
                select(func.count(func.distinct(TransactionRow.customer_id))).where(
                    TransactionRow.week_start >= recent_start
                )
            ),
            "customers": count(CustomerRow),
            "forecast_units_4w": db.scalar(select(func.sum(ForecastRow.p50))),
            "model_wape": wape["model"],
            "naive_wape": wape["naive_last_week"],
            "stockout_risks": risks.get("stockout_risk", 0),
            "overstocks": risks.get("overstock", 0),
            "offers": count(OfferRow),
            "segments": count(SegmentRow),
            "weekly_revenue": [{"week_start": w, "value": v} for w, v in weekly],
        }
