"""Adapter: answer customer questions with SQL.

This read model joins tables owned by several features (sales, segmentation,
offers, catalog). That is allowed for reading: a screen often needs data from
many places. Writing is different: each feature writes only its own tables.
"""

from datetime import timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from grocery.features.catalog.infrastructure.orm import ProductRow, StoreRow
from grocery.features.offers.infrastructure.orm import CustomerFlyerRow, OfferRow
from grocery.features.sales.infrastructure.orm import CustomerRow, TransactionRow, WeeklySalesRow
from grocery.features.segmentation.infrastructure.orm import CustomerFeatureRow, SegmentRow
from grocery.shared.errors import NotFoundError


class SqlCustomerQueries:
    def __init__(self, session: Session) -> None:
        self._db = session

    def page(self, segment_id, store_id, lapsing, limit, offset) -> dict:
        cf = CustomerFeatureRow
        conditions = []
        if segment_id:
            conditions.append(cf.segment_id == segment_id)
        if store_id:
            conditions.append(CustomerRow.home_store_id == store_id)
        if lapsing:
            conditions.append(cf.recency_weeks >= 3)
        base = (
            select(cf, SegmentRow.name, StoreRow.name)
            .join(CustomerRow, CustomerRow.id == cf.customer_id)
            .join(SegmentRow, SegmentRow.id == cf.segment_id)
            .join(StoreRow, StoreRow.id == CustomerRow.home_store_id)
            .where(*conditions)
        )
        total = self._db.scalar(select(func.count()).select_from(base.subquery()))
        rows = self._db.execute(
            base.order_by(cf.weekly_spend.desc()).limit(limit).offset(offset)
        ).all()
        return {
            "total": total,
            "items": [
                {
                    "id": f.customer_id, "segment_id": f.segment_id, "segment": segment,
                    "home_store": store, "weekly_spend": f.weekly_spend,
                    "visits_per_week": f.visits_per_week, "recency_weeks": f.recency_weeks,
                }
                for f, segment, store in rows
            ],
        }  # fmt: skip

    def detail(self, customer_id: int) -> dict:
        db, tx = self._db, TransactionRow
        features = db.get(CustomerFeatureRow, customer_id)
        if features is None:
            raise NotFoundError("Customer not found")
        person = db.get(CustomerRow, customer_id)
        last = db.scalar(select(func.max(WeeklySalesRow.week_start)))

        spend = dict(
            db.execute(
                select(tx.week_start, func.sum(tx.quantity * tx.unit_price))
                .where(tx.customer_id == customer_id, tx.week_start > last - timedelta(weeks=26))
                .group_by(tx.week_start)
            ).all()
        )
        weeks = [last - timedelta(weeks=k) for k in range(25, -1, -1)]

        weeks_bought = func.count(func.distinct(tx.week_start))
        top_products = db.execute(
            select(ProductRow.name, ProductRow.category, weeks_bought, func.sum(tx.quantity))
            .join(ProductRow, ProductRow.id == tx.product_id)
            .where(tx.customer_id == customer_id)
            .group_by(ProductRow.name, ProductRow.category)
            .order_by(weeks_bought.desc())
            .limit(8)
        ).all()

        offers = db.execute(
            select(OfferRow, ProductRow)
            .join(ProductRow, ProductRow.id == OfferRow.product_id)
            .where(OfferRow.customer_id == customer_id)
            .order_by(OfferRow.rank)
        ).all()

        flyer = db.execute(
            select(CustomerFlyerRow, ProductRow)
            .join(ProductRow, ProductRow.id == CustomerFlyerRow.product_id)
            .where(CustomerFlyerRow.customer_id == customer_id)
            .order_by(CustomerFlyerRow.rank)
        ).all()

        return {
            "id": customer_id,
            "segment_id": features.segment_id,
            "segment": db.get(SegmentRow, features.segment_id).name,
            "home_store": db.get(StoreRow, person.home_store_id).name,
            "visits_per_week": features.visits_per_week,
            "avg_basket_value": features.avg_basket_value,
            "avg_items": features.avg_items,
            "weekly_spend": features.weekly_spend,
            "promo_share": features.promo_share,
            "premium_share": features.premium_share,
            "weekend_share": features.weekend_share,
            "recency_weeks": features.recency_weeks,
            "category_shares": features.category_shares,
            "weekly_spend_series": [{"week_start": w, "value": spend.get(w, 0.0)} for w in weeks],
            "top_products": [
                {"product": name, "category": category, "weeks_bought": n, "units": units}
                for name, category, n, units in top_products
            ],
            "offers": [
                {
                    "rank": o.rank, "product_id": p.id, "product": p.name, "brand": p.brand,
                    "quantity": p.quantity, "category": p.category, "offer_type": o.offer_type,
                    "discount": o.discount, "base_price": p.base_price,
                    "offer_price": o.offer_price, "score": o.score, "reason": o.reason,
                }
                for o, p in offers
            ],
            "flyer": [
                {
                    "rank": f.rank, "product": p.name, "category": p.category,
                    "regular_price": p.base_price, "offer_price": f.offer_price,
                    "discount": f.discount, "match": f.match,
                }
                for f, p in flyer
            ],
        }  # fmt: skip
