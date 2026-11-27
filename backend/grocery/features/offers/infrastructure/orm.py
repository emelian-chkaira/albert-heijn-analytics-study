"""Database table of the offers feature."""

from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column

from grocery.shared.database import Base


class OfferRow(Base):
    __tablename__ = "offers"
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    customer_id: Mapped[int] = mapped_column(ForeignKey("customers.id"), index=True)
    rank: Mapped[int]
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id"))
    offer_type: Mapped[str]  # cross_sell | lapsed_favourite | win_back
    discount: Mapped[float]
    offer_price: Mapped[float]
    score: Mapped[float]
    reason: Mapped[str]


class CustomerFlyerRow(Base):
    """This week's flyer items, ordered for one customer by how well they fit."""

    __tablename__ = "customer_flyer"
    customer_id: Mapped[int] = mapped_column(ForeignKey("customers.id"), primary_key=True)
    rank: Mapped[int] = mapped_column(primary_key=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id"), index=True)
    discount: Mapped[float]
    offer_price: Mapped[float]
    match: Mapped[float]  # 0 to 1: how well the product fits this customer
