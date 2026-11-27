"""Ports of the flyer feature."""

from typing import Protocol

import pandas as pd


class DemandModel(Protocol):
    """What the flyer needs from the demand model: units for hypothetical rows."""

    def predict(self, rows: pd.DataFrame) -> pd.DataFrame:
        """Columns p10, p50, p90, same index as ``rows``."""
        ...


class ModelSource(Protocol):
    """Gives the trained model and the rows of the coming weeks (one per store, product, week)."""

    def load(self) -> tuple[DemandModel, pd.DataFrame]: ...


class FlyerRepository(Protocol):
    def save(self, items: pd.DataFrame, orders: pd.DataFrame, week_start: pd.Timestamp) -> None: ...


class FlyerQueries(Protocol):
    def flyer(self) -> dict: ...
    def orders(self, store_id: int | None) -> list[dict]: ...
