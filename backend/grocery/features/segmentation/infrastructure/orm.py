"""Database tables of the segmentation feature."""

from sqlalchemy import JSON, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column

from grocery.shared.database import Base


class SegmentRow(Base):
    __tablename__ = "segments"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str]
    description: Mapped[str]
    size: Mapped[int]
    share: Mapped[float]
    profile: Mapped[dict] = mapped_column(JSON)


class CustomerFeatureRow(Base):
    __tablename__ = "customer_features"
    customer_id: Mapped[int] = mapped_column(ForeignKey("customers.id"), primary_key=True)
    segment_id: Mapped[int] = mapped_column(ForeignKey("segments.id"), index=True)
    visits_per_week: Mapped[float]
    avg_basket_value: Mapped[float]
    avg_items: Mapped[float]
    weekly_spend: Mapped[float]
    promo_share: Mapped[float]
    premium_share: Mapped[float]
    weekend_share: Mapped[float]
    recency_weeks: Mapped[int]
    pca_x: Mapped[float]
    pca_y: Mapped[float]
    category_shares: Mapped[dict] = mapped_column(JSON)
