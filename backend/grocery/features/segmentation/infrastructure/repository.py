"""Adapter: store segments in the SQL database."""

import pandas as pd
from sqlalchemy import Engine

from grocery.features.segmentation.infrastructure.orm import CustomerFeatureRow, SegmentRow
from grocery.shared.database import replace_rows


class SqlSegmentRepository:
    def __init__(self, engine: Engine) -> None:
        self._engine = engine

    def save(self, segments: pd.DataFrame, customers: pd.DataFrame) -> None:
        replace_rows(self._engine, SegmentRow, segments)
        replace_rows(self._engine, CustomerFeatureRow, customers)
