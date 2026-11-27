"""Adapter: store the flyer in the database."""

import pandas as pd
from sqlalchemy import Engine

from grocery.features.flyer.infrastructure.orm import FlyerItemRow, FlyerOrderRow
from grocery.shared.database import replace_rows


class SqlFlyerRepository:
    def __init__(self, engine: Engine) -> None:
        self._engine = engine

    def save(self, items: pd.DataFrame, orders: pd.DataFrame, week_start: pd.Timestamp) -> None:
        replace_rows(self._engine, FlyerItemRow, items.assign(week_start=week_start))
        replace_rows(self._engine, FlyerOrderRow, orders)
