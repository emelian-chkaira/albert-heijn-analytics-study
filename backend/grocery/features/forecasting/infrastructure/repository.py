"""Adapter: store forecasting results in the SQL database."""

import pandas as pd
from sqlalchemy import Engine

from grocery.features.forecasting.infrastructure.orm import (
    ForecastMetricRow,
    ForecastRow,
    InventoryRiskRow,
)
from grocery.shared.database import replace_rows


class SqlForecastRepository:
    def __init__(self, engine: Engine) -> None:
        self._engine = engine

    def save(self, forecasts: pd.DataFrame, metrics: pd.DataFrame, risks: pd.DataFrame) -> None:
        replace_rows(self._engine, ForecastRow, forecasts)
        replace_rows(self._engine, ForecastMetricRow, metrics)
        replace_rows(self._engine, InventoryRiskRow, risks)
