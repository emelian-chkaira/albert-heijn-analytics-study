"""Adapter: store offers in the SQL database."""

import pandas as pd
from sqlalchemy import Engine

from grocery.features.offers.infrastructure.orm import CustomerFlyerRow, OfferRow
from grocery.shared.database import replace_rows


class SqlOfferRepository:
    def __init__(self, engine: Engine) -> None:
        self._engine = engine

    def save(self, offers: pd.DataFrame, customer_flyer: pd.DataFrame) -> None:
        replace_rows(self._engine, OfferRow, offers)
        replace_rows(self._engine, CustomerFlyerRow, customer_flyer)
