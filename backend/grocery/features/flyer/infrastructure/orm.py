"""Database tables of the flyer feature."""

from datetime import date

from sqlalchemy import JSON, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column

from grocery.shared.database import Base


class FlyerItemRow(Base):
    __tablename__ = "flyer_items"
    rank: Mapped[int] = mapped_column(primary_key=True)
    week_start: Mapped[date]
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id"))
    role: Mapped[str]  # margin driver | traffic builder
    discount: Mapped[float]
    offer_price: Mapped[float]
    base_units: Mapped[float]
    promo_units: Mapped[float]
    extra_units: Mapped[float]
    uplift: Mapped[float]
    extra_revenue: Mapped[float]
    extra_margin: Mapped[float]
    overstock_share: Mapped[float]
    stockout_share: Mapped[float]
    ladder: Mapped[list] = mapped_column(JSON)  # units and extra margin at every discount level
    reason: Mapped[str]


class FlyerOrderRow(Base):
    """Per branch and flyer product: expected demand and what to add to the shelf."""

    __tablename__ = "flyer_orders"
    store_id: Mapped[int] = mapped_column(ForeignKey("stores.id"), primary_key=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id"), primary_key=True)
    base_units: Mapped[float]
    promo_units: Mapped[float]
    high_units: Mapped[float]
    stock_on_hand: Mapped[int]
    order_units: Mapped[int]
