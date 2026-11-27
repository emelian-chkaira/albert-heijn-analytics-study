"""Ports of the sales feature."""

from dataclasses import dataclass
from typing import Protocol

import pandas as pd


@dataclass(frozen=True)
class SalesData:
    """Everything a retailer's till and loyalty systems would hand over."""

    customers: pd.DataFrame  # id, home_store_id, true_archetype
    transactions: pd.DataFrame  # one row per receipt line
    promo_calendar: pd.DataFrame  # product_id, week_start, discount (includes future weeks)


class ShopperSource(Protocol):
    """Where receipts come from. Today a simulation; with a real retailer, their data."""

    def load(self, stores: pd.DataFrame, products: pd.DataFrame) -> SalesData: ...


class SalesRepository(Protocol):
    def save(self, data: SalesData, weekly: pd.DataFrame) -> None: ...
