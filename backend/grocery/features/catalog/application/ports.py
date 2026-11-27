"""Ports of the catalog feature.

A port is an interface the application layer needs but does not implement. The
infrastructure layer provides the implementation (an "adapter"). The use case
only knows the port, so the data could come from files today and from a
retailer's product system tomorrow without changing the use case.
"""

from typing import Protocol

import pandas as pd


class OpenDataSource(Protocol):
    """Raw public data about the retailer."""

    def stores(self) -> list[dict]: ...
    def products(self) -> list[dict]: ...
    def prices(self) -> list[dict]: ...


class CatalogRepository(Protocol):
    """Where the finished catalog is stored."""

    def save(self, stores: pd.DataFrame, products: pd.DataFrame) -> None: ...


class CatalogQueries(Protocol):
    """Read side: what the web API asks about the catalog."""

    def meta(self) -> dict: ...
