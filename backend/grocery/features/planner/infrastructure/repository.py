"""Adapter: store the planner's demand table."""

import pandas as pd
from sqlalchemy import Engine

from grocery.features.planner.infrastructure.orm import (
    PlannerDemandRow,
    PublishedFlyerRow,
    SavedPlanRow,
)
from grocery.shared.database import UserBase, replace_rows


class SqlPlannerRepository:
    def __init__(self, engine: Engine) -> None:
        self._engine = engine

    def save(self, demand: pd.DataFrame) -> None:
        replace_rows(self._engine, PlannerDemandRow, demand)
        # Saved plans are the user's own: create the table once, never drop it.
        UserBase.metadata.create_all(
            self._engine, tables=[SavedPlanRow.__table__, PublishedFlyerRow.__table__]
        )
