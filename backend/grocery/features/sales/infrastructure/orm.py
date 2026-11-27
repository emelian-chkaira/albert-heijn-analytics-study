"""Database tables of the sales feature."""

from datetime import date

from sqlalchemy import ForeignKey, Index
from sqlalchemy.orm import Mapped, mapped_column

from grocery.shared.database import Base


class CustomerRow(Base):
    __tablename__ = "customers"
    id: Mapped[int] = mapped_column(primary_key=True)
    home_store_id: Mapped[int] = mapped_column(ForeignKey("stores.id"))
    # Hidden label from the simulation. No model reads it; it is only used to
    # check whether the segmentation recovers real groups.
    true_archetype: Mapped[str]


class PromoRow(Base):
    """Planned chain-wide promotions, including the next four weeks."""

    __tablename__ = "promo_calendar"
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id"), primary_key=True)
    week_start: Mapped[date] = mapped_column(primary_key=True)
    discount: Mapped[float]


class TransactionRow(Base):
    """One line of a till receipt: a customer bought N units of a product."""

    __tablename__ = "transactions"
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    customer_id: Mapped[int] = mapped_column(ForeignKey("customers.id"))
    store_id: Mapped[int] = mapped_column(ForeignKey("stores.id"))
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id"))
    date: Mapped[date]
    week_start: Mapped[date]
    quantity: Mapped[int]
    unit_price: Mapped[float]
    on_promo: Mapped[bool]

    __table_args__ = (
        Index("ix_tx_customer_week", "customer_id", "week_start"),
        Index("ix_tx_week", "week_start"),
    )


class WeeklySalesRow(Base):
    """Units and revenue per store, product and week (zero-filled grid)."""

    __tablename__ = "weekly_sales"
    store_id: Mapped[int] = mapped_column(ForeignKey("stores.id"), primary_key=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id"), primary_key=True)
    week_start: Mapped[date] = mapped_column(primary_key=True)
    units: Mapped[int]
    revenue: Mapped[float]
    discount: Mapped[float]
