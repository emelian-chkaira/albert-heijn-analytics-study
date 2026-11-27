"""Ports of the forecasting feature."""

from typing import Protocol

import pandas as pd


class DemandModel(Protocol):
    """A model that learns from feature rows and predicts units with a range."""

    def fit(self, train: pd.DataFrame) -> "DemandModel": ...

    def predict(self, rows: pd.DataFrame) -> pd.DataFrame:
        """Columns p10, p50, p90, same index as ``rows``."""
        ...

    def feature_importance(self, rows: pd.DataFrame) -> list[dict]: ...


class ModelStore(Protocol):
    """Keeps the trained model and its serving rows between pipeline and API."""

    def save(self, model: DemandModel, serving_rows: pd.DataFrame) -> None: ...
    def load(self) -> tuple[DemandModel, pd.DataFrame]: ...


class StockSource(Protocol):
    """Current stock per store and product. Simulated here; an ERP system in real life."""

    def stock_on_hand(self, recent_demand: pd.DataFrame) -> pd.DataFrame: ...


class ForecastRepository(Protocol):
    def save(self, forecasts: pd.DataFrame, metrics: pd.DataFrame, risks: pd.DataFrame) -> None: ...


class ForecastQueries(Protocol):
    """Read side: what the web API asks about forecasts."""

    def series(self, store_id: int | None, product_id: int | None, category: str | None,
               weeks: int) -> dict: ...  # fmt: skip
    def risks(self, store_id: int | None, status: str | None) -> list[dict]: ...
    def metrics(self) -> dict: ...
    def product_price(self, store_id: int, product_id: int) -> float: ...
