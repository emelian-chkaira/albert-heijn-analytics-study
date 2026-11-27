"""Database tables of the forecasting feature."""

from datetime import date

from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column

from grocery.shared.database import Base


class ForecastRow(Base):
    __tablename__ = "forecasts"
    store_id: Mapped[int] = mapped_column(ForeignKey("stores.id"), primary_key=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id"), primary_key=True)
    week_start: Mapped[date] = mapped_column(primary_key=True)
    horizon: Mapped[int]
    p10: Mapped[float]
    p50: Mapped[float]
    p90: Mapped[float]


class ForecastMetricRow(Base):
    """Backtest error per method and horizon (horizon 0 = all horizons)."""

    __tablename__ = "forecast_metrics"
    model: Mapped[str] = mapped_column(primary_key=True)
    horizon: Mapped[int] = mapped_column(primary_key=True)
    wape: Mapped[float]
    mae: Mapped[float]
    bias: Mapped[float]


class InventoryRiskRow(Base):
    __tablename__ = "inventory_risks"
    store_id: Mapped[int] = mapped_column(ForeignKey("stores.id"), primary_key=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id"), primary_key=True)
    stock_on_hand: Mapped[int]
    forecast_4w: Mapped[float]
    weeks_of_cover: Mapped[float]
    status: Mapped[str]  # stockout_risk | ok | overstock
