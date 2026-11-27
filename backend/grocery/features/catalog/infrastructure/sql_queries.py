"""Adapter: answer catalog questions with SQL."""

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from grocery.features.catalog.infrastructure.orm import ProductRow, StoreRow
from grocery.features.sales.infrastructure.orm import CustomerRow, TransactionRow, WeeklySalesRow


class SqlCatalogQueries:
    def __init__(self, session: Session) -> None:
        self._db = session

    def meta(self) -> dict:
        db = self._db
        first, last = db.execute(
            select(func.min(WeeklySalesRow.week_start), func.max(WeeklySalesRow.week_start))
        ).one()
        products = db.scalars(
            select(ProductRow).order_by(ProductRow.category, ProductRow.name)
        ).all()
        return {
            "stores": db.scalars(select(StoreRow).order_by(StoreRow.id)).all(),
            "products": products,
            "categories": sorted({p.category for p in products}),
            "first_week": first,
            "last_week": last,
            "customers": db.scalar(select(func.count()).select_from(CustomerRow)),
            "transaction_lines": db.scalar(select(func.count()).select_from(TransactionRow)),
            "real_prices": sum(p.price_source == "open_prices" for p in products),
        }
