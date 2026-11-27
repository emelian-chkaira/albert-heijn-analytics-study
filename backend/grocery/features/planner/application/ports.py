"""Ports of the flyer planner."""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import date
from typing import Protocol

import pandas as pd


class DemandModel(Protocol):
    def fit(self, train: pd.DataFrame) -> "DemandModel": ...
    def predict(self, rows: pd.DataFrame) -> pd.DataFrame:
        """Columns p10, p50, p90, same index as ``rows``."""
        ...


ModelFactory = Callable[[], DemandModel]


@dataclass(frozen=True)
class PlannerInputs:
    demand: pd.DataFrame  # week_start, product_id, discount, units, high_units
    products: pd.DataFrame  # id, name, category, base_price, unit_cost
    risks: pd.DataFrame  # product_id, stock_on_hand, forecast_4w, status (per branch)
    promotions: pd.DataFrame  # product_id, week_start, discount: past and planned
    accuracy: list[dict]  # weeks ahead, wape, naive_wape


class PlannerData(Protocol):
    def inputs(self) -> PlannerInputs: ...
    def weekly_sales(self) -> tuple[pd.DataFrame, pd.DataFrame]:
        """(week_start, product_id, units, discount) chain totals, and the products."""
        ...


class FlyerBoard(Protocol):
    """Where published flyers are kept."""

    def next_week(self) -> date:
        """The week of the next flyer: the only one that can be published."""
        ...

    def get(self, week: date) -> dict | None: ...
    def put(self, week: date, items: list[dict]) -> dict: ...
    def remove(self, week: date) -> None: ...


class PlanArchive(Protocol):
    def list(self) -> list[dict]: ...
    def add(self, name: str, settings: dict, totals: dict) -> dict: ...
    def remove(self, plan_id: int) -> None: ...
