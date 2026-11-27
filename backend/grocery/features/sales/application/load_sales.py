"""Use case: obtain receipts and aggregate them to weekly sales."""

from dataclasses import dataclass

import pandas as pd

from grocery.features.sales.application.ports import SalesData, ShopperSource
from grocery.features.sales.domain.weekly import weekly_sales


@dataclass(frozen=True)
class LoadedSales:
    data: SalesData
    weekly: pd.DataFrame


class LoadSales:
    def __init__(self, source: ShopperSource) -> None:
        self._source = source

    def execute(self, stores: pd.DataFrame, products: pd.DataFrame) -> LoadedSales:
        data = self._source.load(stores, products)
        weekly = weekly_sales(data.transactions, stores["id"], products["id"], data.promo_calendar)
        return LoadedSales(data, weekly)
