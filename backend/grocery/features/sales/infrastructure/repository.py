"""Adapter: store sales data in the SQL database."""

import pandas as pd
from sqlalchemy import Engine

from grocery.features.sales.application.ports import SalesData
from grocery.features.sales.infrastructure.orm import (
    CustomerRow,
    PromoRow,
    TransactionRow,
    WeeklySalesRow,
)
from grocery.shared.database import replace_rows


class SqlSalesRepository:
    def __init__(self, engine: Engine) -> None:
        self._engine = engine

    def save(self, data: SalesData, weekly: pd.DataFrame) -> None:
        replace_rows(self._engine, CustomerRow, data.customers)
        replace_rows(self._engine, PromoRow, data.promo_calendar)
        replace_rows(self._engine, TransactionRow, data.transactions)
        replace_rows(self._engine, WeeklySalesRow, weekly)
