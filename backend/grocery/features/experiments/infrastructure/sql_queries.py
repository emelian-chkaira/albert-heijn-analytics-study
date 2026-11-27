"""Adapter: how many shoppers buy each product in an ordinary week."""

from datetime import timedelta

from sqlalchemy import distinct, func, select
from sqlalchemy.orm import Session

from grocery.features.catalog.infrastructure.orm import ProductRow
from grocery.features.sales.infrastructure.orm import TransactionRow
from grocery.shared.errors import NotReadyError

WEEKS = 8


class SqlShopperShares:
    def __init__(self, session: Session) -> None:
        self._db = session

    def weekly_shares(self) -> dict:
        t, p = TransactionRow, ProductRow
        last = self._db.scalar(select(func.max(t.week_start)))
        if last is None:
            raise NotReadyError("There are no receipts yet. Run the pipeline.")
        recent = t.week_start > last - timedelta(weeks=WEEKS)
        # Shopper-weeks: one shopper in one week counts once.
        shoppers = sum(
            n for (n,) in self._db.execute(
                select(func.count(distinct(t.customer_id))).where(recent).group_by(t.week_start)
            )
        )  # fmt: skip
        bought: dict[int, int] = {}
        for product, n in self._db.execute(
            select(t.product_id, func.count(distinct(t.customer_id)))
            .where(recent)
            .group_by(t.week_start, t.product_id)
        ):
            bought[product] = bought.get(product, 0) + n
        products = self._db.execute(select(p.id, p.name, p.category).order_by(p.name))
        return {
            "weekly_shoppers": round(shoppers / WEEKS),
            "weeks": WEEKS,
            "products": [
                {"product_id": i, "name": name, "category": c, "share": bought[i] / shoppers}
                for i, name, c in products
                if bought.get(i)
            ],
        }
