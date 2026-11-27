"""Use case: turn the shop's tables into the analysis datasets."""

import pandas as pd

from grocery.features.warehouse.application.ports import MartWriter
from grocery.features.warehouse.domain import marts


class BuildMarts:
    def __init__(self, writer: MartWriter) -> None:
        self._writer = writer

    def execute(
        self,
        *,
        stores: pd.DataFrame,
        products: pd.DataFrame,
        transactions: pd.DataFrame,
        weekly: pd.DataFrame,
        promo_calendar: pd.DataFrame,
        segments: pd.DataFrame,
    ) -> dict[str, int]:
        lines = marts.sales_lines(transactions, products, stores, promo_calendar)
        return self._writer.write(
            {
                "sales_lines": lines,
                "baskets": marts.baskets(lines),
                "weekly_product": marts.weekly_product(weekly, products, stores),
                "customers": marts.customers(lines, segments),
            }
        )
