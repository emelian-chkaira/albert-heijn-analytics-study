"""Adapter: answer flyer questions with SQL."""

from datetime import date

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from grocery.features.catalog.infrastructure.orm import ProductRow, StoreRow
from grocery.features.flyer.infrastructure.orm import FlyerItemRow, FlyerOrderRow
from grocery.features.offers.infrastructure.orm import CustomerFlyerRow
from grocery.features.sales.infrastructure.orm import PromoRow
from grocery.features.segmentation.infrastructure.orm import CustomerFeatureRow, SegmentRow
from grocery.shared.errors import NotReadyError
from grocery.shared.reports import load_report

SUMMARY_KEYS = (
    "items", "margin_drivers", "traffic_builders", "extra_units", "extra_revenue",
    "extra_margin", "driver_margin", "builder_margin_cost", "avg_discount",
    "branch_order_units",
)  # fmt: skip
TOP_PICKS = 3  # a customer "is a target" for a flyer item when it is in their top 3


class SqlFlyerQueries:
    def __init__(self, session: Session) -> None:
        self._db = session

    def flyer(self) -> dict:
        db, item, product = self._db, FlyerItemRow, ProductRow
        rows = db.execute(
            select(item, product.name, product.category, product.base_price, product.quantity)
            .join(product, product.id == item.product_id)
            .order_by(item.rank)
        ).all()
        if not rows:
            raise NotReadyError("The flyer has not been built yet. Run the pipeline.")

        # Which segment likes each flyer item most: customers who have it in their top 3.
        segment_size = dict(db.execute(select(SegmentRow.name, SegmentRow.size)).all())
        fans = db.execute(
            select(CustomerFlyerRow.product_id, SegmentRow.name, func.count())
            .join(
                CustomerFeatureRow, CustomerFeatureRow.customer_id == CustomerFlyerRow.customer_id
            )
            .join(SegmentRow, SegmentRow.id == CustomerFeatureRow.segment_id)
            .where(CustomerFlyerRow.rank <= TOP_PICKS)
            .group_by(CustomerFlyerRow.product_id, SegmentRow.name)
        ).all()
        best: dict[int, tuple[str, float]] = {}
        for product_id, name, count in fans:
            share = count / segment_size[name]
            if product_id not in best or share > best[product_id][1]:
                best[product_id] = (name, share)

        items = []
        for row, name, category, price, quantity in rows:
            row = row[0] if isinstance(row, tuple) else row
            items.append(
                {
                    "rank": row.rank, "product_id": row.product_id, "role": row.role,
                    "product": name,
                    "category": category, "quantity": quantity, "regular_price": price,
                    "offer_price": row.offer_price, "discount": row.discount,
                    "base_units": row.base_units, "promo_units": row.promo_units,
                    "extra_units": row.extra_units, "uplift": row.uplift,
                    "extra_revenue": row.extra_revenue, "extra_margin": row.extra_margin,
                    "ladder": row.ladder, "reason": row.reason,
                    "best_segment": best.get(row.product_id, (None, 0.0))[0],
                    "best_segment_share": best.get(row.product_id, (None, 0.0))[1],
                }
            )  # fmt: skip
        report = load_report(db, "flyer")
        return {
            "week_start": report["week_start"],
            "summary": {k: report[k] for k in SUMMARY_KEYS},
            "items": items,
            "excluded": report["excluded"],
            "planned": self._planned(date.fromisoformat(report["week_start"])),
        }  # fmt: skip

    def _planned(self, week_start: date) -> list[dict]:
        """Promotions already on the calendar for the flyer week."""
        rows = self._db.execute(
            select(ProductRow, PromoRow.discount)
            .join(PromoRow, PromoRow.product_id == ProductRow.id)
            .where(PromoRow.week_start == week_start, PromoRow.discount > 0)
            .order_by(ProductRow.category, ProductRow.name)
        ).all()
        return [
            {
                "product_id": p.id, "product": p.name, "category": p.category,
                "quantity": p.quantity, "regular_price": p.base_price,
                "offer_price": round(p.base_price * (1 - discount), 2), "discount": discount,
            }
            for p, discount in rows
        ]  # fmt: skip

    def orders(self, store_id: int | None) -> list[dict]:
        db, order = self._db, FlyerOrderRow
        query = (
            select(order, ProductRow.name, StoreRow.name, StoreRow.city)
            .join(ProductRow, ProductRow.id == order.product_id)
            .join(StoreRow, StoreRow.id == order.store_id)
            .order_by(order.store_id, order.product_id)
        )
        if store_id:
            query = query.where(order.store_id == store_id)
        return [
            {
                "store_id": o.store_id, "store": f"{city}", "product_id": o.product_id,
                "product": product, "base_units": o.base_units, "promo_units": o.promo_units,
                "high_units": o.high_units, "stock_on_hand": o.stock_on_hand,
                "order_units": o.order_units,
            }
            for o, product, _store, city in db.execute(query).all()
        ]  # fmt: skip
