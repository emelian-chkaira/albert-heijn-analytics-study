from typing import Protocol

import pandas as pd


class SalesHistory(Protocol):
    def daily(self, metric: str, filters: dict[str, str | None]) -> pd.DataFrame:
        """Columns date and value."""
        ...

    def quarterly(self, metric: str, split: str | None) -> pd.DataFrame:
        """Columns quarter, group and value."""
        ...

    def span(self) -> tuple[pd.Timestamp, pd.Timestamp]: ...

    def describe(self, metric: str) -> dict:
        """label, unit and whether daily values can be added up."""
        ...

    def options(self) -> dict: ...
