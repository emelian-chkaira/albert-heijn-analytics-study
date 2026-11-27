"""Tables of things the user made. They survive pipeline runs (see UserBase)."""

from datetime import datetime

from sqlalchemy import JSON, String
from sqlalchemy.orm import Mapped, mapped_column

from grocery.shared.database import UserBase


class KpiRow(UserBase):
    __tablename__ = "kpis"
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(80))
    metric: Mapped[str] = mapped_column(String(40))
    target: Mapped[float]
    direction: Mapped[str] = mapped_column(String(4))
    category: Mapped[str | None]
    branch: Mapped[str | None]


class PinRow(UserBase):
    __tablename__ = "pins"
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    title: Mapped[str] = mapped_column(String(120))
    dataset: Mapped[str] = mapped_column(String(40))
    analysis: Mapped[str] = mapped_column(String(60))
    inputs: Mapped[dict] = mapped_column(JSON)
    created_at: Mapped[datetime]
