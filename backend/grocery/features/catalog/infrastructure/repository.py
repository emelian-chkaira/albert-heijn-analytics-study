"""Adapter: store the catalog in the SQL database."""

import pandas as pd
from sqlalchemy import Engine

from grocery.features.catalog.infrastructure.orm import ProductRow, StoreRow
from grocery.shared.database import replace_rows

STORE_COLUMNS = [
    "id",
    "name",
    "city",
    "street",
    "postcode",
    "store_number",
    "lat",
    "lon",
    "catchment",
]
PRODUCT_COLUMNS = ["id", "barcode", "name", "brand", "quantity", "category", "tier",
                   "base_price", "unit_cost", "price_source", "nutriscore"]  # fmt: skip


class SqlCatalogRepository:
    def __init__(self, engine: Engine) -> None:
        self._engine = engine

    def save(self, stores: pd.DataFrame, products: pd.DataFrame) -> None:
        replace_rows(self._engine, StoreRow, stores[STORE_COLUMNS])
        replace_rows(self._engine, ProductRow, products[PRODUCT_COLUMNS])
