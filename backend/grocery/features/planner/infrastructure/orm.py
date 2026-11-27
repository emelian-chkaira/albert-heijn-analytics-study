"""Database tables of the flyer planner."""

from datetime import date, datetime

from sqlalchemy import JSON, ForeignKey, func
from sqlalchemy.orm import Mapped, mapped_column

from grocery.shared.database import Base, UserBase


class PlannerDemandRow(Base):
    """Predicted units of a week ahead, all branches together, at one discount level."""

    __tablename__ = "planner_demand"
    week_start: Mapped[date] = mapped_column(primary_key=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id"), primary_key=True)
    discount: Mapped[float] = mapped_column(primary_key=True)
    units: Mapped[float]
    high_units: Mapped[float]


class PublishedFlyerRow(UserBase):
    """The draft the planner published for a week: what the shopper flyer shows instead."""

    __tablename__ = "published_flyers"
    week_start: Mapped[date] = mapped_column(primary_key=True)
    items: Mapped[list] = mapped_column(JSON)  # product_id, discount, offer_price
    published_at: Mapped[datetime] = mapped_column(server_default=func.now())


class SavedPlanRow(UserBase):
    """A plan the user kept: its settings (including pins) and totals at that moment."""

    __tablename__ = "saved_plans"
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    name: Mapped[str]
    settings: Mapped[dict] = mapped_column(JSON)
    totals: Mapped[dict] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())
