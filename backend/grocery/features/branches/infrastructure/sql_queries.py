"""Adapter: analyse every branch with SQL (a read model across features)."""

from datetime import timedelta

import pandas as pd
from sqlalchemy import case, func, select
from sqlalchemy.orm import Session

from grocery.features.branches.domain.insights import branch_insights, index
from grocery.features.catalog.infrastructure.orm import ProductRow, StoreRow
from grocery.features.flyer.infrastructure.orm import FlyerOrderRow
from grocery.features.forecasting.infrastructure.orm import ForecastRow, InventoryRiskRow
from grocery.features.sales.infrastructure.orm import CustomerRow, TransactionRow, WeeklySalesRow
from grocery.features.segmentation.infrastructure.orm import CustomerFeatureRow, SegmentRow
from grocery.shared.errors import NotFoundError

RECENT_WEEKS = 4
MIX_WEEKS = 12


def _segment_counts() -> object:
    return (
        select(
            CustomerRow.home_store_id.label("store_id"),
            SegmentRow.name,
            func.count().label("n"),
        )
        .join(CustomerFeatureRow, CustomerFeatureRow.customer_id == CustomerRow.id)
        .join(SegmentRow, SegmentRow.id == CustomerFeatureRow.segment_id)
        .group_by(CustomerRow.home_store_id, SegmentRow.name)
    )


class SqlBranchQueries:
    def __init__(self, session: Session) -> None:
        self._db = session

    # ------------------------------------------------------------------ helpers
    def _last_week(self):
        return self._db.scalar(select(func.max(WeeklySalesRow.week_start)))

    def _frame(self, query) -> pd.DataFrame:
        return pd.read_sql(query, self._db.connection())

    def _table(self) -> pd.DataFrame:
        """One row per branch with every headline number."""
        db, ws = self._db, WeeklySalesRow
        last = self._last_week()
        recent = last - timedelta(weeks=RECENT_WEEKS - 1)
        previous = last - timedelta(weeks=2 * RECENT_WEEKS - 1)

        stores = self._frame(select(StoreRow))
        weekly = self._frame(
            select(ws.store_id, ws.week_start, func.sum(ws.revenue).label("revenue"))
            .where(ws.week_start >= previous)
            .group_by(ws.store_id, ws.week_start)
        )
        weekly["week_start"] = pd.to_datetime(weekly["week_start"])
        is_recent = weekly["week_start"] >= pd.Timestamp(recent)
        now = weekly[is_recent].groupby("store_id")["revenue"].sum()
        before = weekly[~is_recent].groupby("store_id")["revenue"].sum()

        customers = self._frame(
            select(CustomerRow.home_store_id.label("store_id"), func.count().label("customers"))
            .group_by(CustomerRow.home_store_id)
        ).set_index("store_id")["customers"]  # fmt: skip

        tx = TransactionRow
        visit_value = (
            select(
                tx.store_id, tx.customer_id, tx.date,
                func.sum(tx.quantity * tx.unit_price).label("value"),
                func.sum(
                    case((tx.on_promo.is_(True), tx.quantity * tx.unit_price), else_=0.0)
                ).label("promo_value"),
            )
            .where(tx.week_start >= recent)
            .group_by(tx.store_id, tx.customer_id, tx.date)
            .subquery()
        )  # fmt: skip
        visits = self._frame(
            select(
                visit_value.c.store_id,
                func.avg(visit_value.c.value).label("avg_basket"),
                (func.sum(visit_value.c.promo_value) / func.sum(visit_value.c.value)).label(
                    "promo_share"
                ),
            ).group_by(visit_value.c.store_id)
        ).set_index("store_id")

        risks = self._frame(
            select(InventoryRiskRow.store_id, InventoryRiskRow.status, func.count().label("n"))
            .group_by(InventoryRiskRow.store_id, InventoryRiskRow.status)
        ).pivot_table(index="store_id", columns="status", values="n", fill_value=0)  # fmt: skip

        fc = ForecastRow
        forecast = self._frame(
            select(fc.store_id, func.sum(fc.p50 * ProductRow.base_price).label("forecast"))
            .join(ProductRow, ProductRow.id == fc.product_id)
            .group_by(fc.store_id)
        ).set_index("store_id")["forecast"]

        top_segment = (
            self._frame(_segment_counts())
            .sort_values("n", ascending=False)
            .drop_duplicates("store_id")
            .set_index("store_id")["name"]
        )

        out = stores.set_index("id")
        out["customers"] = customers
        out["revenue_4w"] = now
        out["growth"] = now / before - 1
        out["avg_basket"] = visits["avg_basket"]
        out["promo_share"] = visits["promo_share"].fillna(0)
        out["revenue_per_customer"] = out["revenue_4w"] / out["customers"]
        network_rpc = out["revenue_4w"].sum() / out["customers"].sum()
        out["spend_index"] = [index(v, network_rpc) for v in out["revenue_per_customer"]]
        out["forecast_revenue_4w"] = forecast
        out["stockout_risks"] = risks.get("stockout_risk", 0)
        out["overstocks"] = risks.get("overstock", 0)
        out["top_segment"] = top_segment
        del db
        return out.fillna({"stockout_risks": 0, "overstocks": 0}).reset_index()

    @staticmethod
    def _row(row: pd.Series) -> dict:
        return {
            "id": int(row["id"]), "name": row["name"], "city": row["city"],
            "catchment": row["catchment"], "lat": row["lat"], "lon": row["lon"],
            "customers": int(row["customers"]), "revenue_4w": float(row["revenue_4w"]),
            "growth": float(row["growth"]), "avg_basket": float(row["avg_basket"]),
            "promo_share": float(row["promo_share"]),
            "revenue_per_customer": float(row["revenue_per_customer"]),
            "spend_index": int(row["spend_index"]),
            "forecast_revenue_4w": float(row["forecast_revenue_4w"]),
            "stockout_risks": int(row["stockout_risks"]), "overstocks": int(row["overstocks"]),
            "top_segment": row["top_segment"],
        }  # fmt: skip

    # --------------------------------------------------------------- public API
    def branches(self) -> list[dict]:
        table = self._table().sort_values("revenue_4w", ascending=False)
        return [self._row(r) for _, r in table.iterrows()]

    def detail(self, store_id: int) -> dict:
        table = self._table()
        if store_id not in set(table["id"]):
            raise NotFoundError("Branch not found")
        row = table[table["id"] == store_id].iloc[0]
        branch = self._row(row)
        network = {
            "revenue_per_customer": float(table["revenue_4w"].sum() / table["customers"].sum()),
            "growth": float(
                table["revenue_4w"].sum() / (table["revenue_4w"] / (1 + table["growth"])).sum() - 1
            ),
        }

        db, ws, last = self._db, WeeklySalesRow, self._last_week()
        series = dict(
            db.execute(
                select(ws.week_start, func.sum(ws.revenue))
                .where(ws.store_id == store_id, ws.week_start > last - timedelta(weeks=26))
                .group_by(ws.week_start)
            ).all()
        )
        weeks = [last - timedelta(weeks=k) for k in range(25, -1, -1)]

        mix_start = last - timedelta(weeks=MIX_WEEKS - 1)
        by_category = self._frame(
            select(ws.store_id, ProductRow.category, func.sum(ws.revenue).label("revenue"))
            .join(ProductRow, ProductRow.id == ws.product_id)
            .where(ws.week_start >= mix_start)
            .group_by(ws.store_id, ProductRow.category)
        )
        categories = _mix(by_category, store_id, "category", "revenue")

        by_segment = self._frame(_segment_counts())
        segments = _mix(by_segment, store_id, "name", "n")

        top_products = db.execute(
            select(ProductRow.name, ProductRow.category, func.sum(ws.units), func.sum(ws.revenue))
            .join(ProductRow, ProductRow.id == ws.product_id)
            .where(
                ws.store_id == store_id, ws.week_start >= last - timedelta(weeks=RECENT_WEEKS - 1)
            )
            .group_by(ProductRow.name, ProductRow.category)
            .order_by(func.sum(ws.revenue).desc())
            .limit(8)
        ).all()

        risk = InventoryRiskRow
        risks = db.execute(
            select(ProductRow.name, risk)
            .join(ProductRow, ProductRow.id == risk.product_id)
            .where(risk.store_id == store_id, risk.status != "ok")
            .order_by(risk.status.desc(), risk.weeks_of_cover)
        ).all()  # "stockout_risk" sorts after "overstock", so descending puts it first
        risk_rows = [
            {"product": name, "status": r.status, "stock_on_hand": r.stock_on_hand,
             "forecast_4w": r.forecast_4w, "weeks_of_cover": r.weeks_of_cover}
            for name, r in risks
        ]  # fmt: skip
        stockouts = [r["product"] for r in risk_rows if r["status"] == "stockout_risk"]
        overstocks = [r["product"] for r in risk_rows if r["status"] == "overstock"]

        order = FlyerOrderRow
        prep = db.execute(
            select(ProductRow.name, order)
            .join(ProductRow, ProductRow.id == order.product_id)
            .where(order.store_id == store_id)
            .order_by(order.order_units.desc())
        ).all()

        return {
            "branch": branch,
            "weekly_revenue": [
                {"week_start": w, "value": float(series.get(w, 0.0))} for w in weeks
            ],
            "categories": categories,
            "segments": segments,
            "top_products": [
                {"product": n, "category": c, "units": int(u), "revenue": float(r)}
                for n, c, u, r in top_products
            ],
            "risks": risk_rows[:12],
            "flyer_prep": [
                {"product": n, "base_units": o.base_units, "promo_units": o.promo_units,
                 "stock_on_hand": o.stock_on_hand, "order_units": o.order_units}
                for n, o in prep
            ],
            "insights": branch_insights(
                branch, network, categories, segments, stockouts, overstocks
            ),
        }  # fmt: skip


def _mix(frame: pd.DataFrame, store_id: int, label: str, value: str) -> list[dict]:
    """Share of the branch per label, next to the network share and an index (100 = equal)."""
    network = frame.groupby(label)[value].sum()
    network_share = network / network.sum()
    own = (
        frame[frame["store_id"] == store_id]
        .set_index(label)[value]
        .reindex(network.index)
        .fillna(0)
    )
    share = own / own.sum() if own.sum() else own
    rows = [
        {"name": name, "share": float(share[name]), "network_share": float(network_share[name]),
         "index": index(share[name], network_share[name])}
        for name in network.index
    ]  # fmt: skip
    return sorted(rows, key=lambda r: -r["network_share"])
