"""Adapter: answer offer questions with SQL."""

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from grocery.features.catalog.infrastructure.orm import ProductRow
from grocery.features.offers.infrastructure.orm import OfferRow
from grocery.shared.reports import load_report


class SqlOfferQueries:
    def __init__(self, session: Session) -> None:
        self._db = session

    def summary(self) -> dict:
        offer = OfferRow
        by_type = self._db.execute(
            select(offer.offer_type, func.count(), func.avg(offer.discount)).group_by(
                offer.offer_type
            )
        ).all()
        top = self._db.execute(
            select(ProductRow.name, ProductRow.category, func.count().label("n"))
            .select_from(offer)
            .join(ProductRow, ProductRow.id == offer.product_id)
            .group_by(ProductRow.name, ProductRow.category)
            .order_by(func.count().desc())
            .limit(10)
        ).all()
        return {
            "evaluation": load_report(self._db, "offers"),
            "by_type": [{"offer_type": t, "offers": n, "avg_discount": d} for t, n, d in by_type],
            "top_products": [{"product": p, "category": c, "offers": n} for p, c, n in top],
            "customers_with_offers": self._db.scalar(
                select(func.count(func.distinct(offer.customer_id)))
            ),
        }
