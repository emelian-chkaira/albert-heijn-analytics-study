"""Ports of the offers feature."""

from typing import Protocol

import numpy as np
import pandas as pd


class OfferRepository(Protocol):
    def save(self, offers: pd.DataFrame, customer_flyer: pd.DataFrame) -> None: ...


class OfferQueries(Protocol):
    def summary(self) -> dict: ...


class PropensityModel(Protocol):
    """Learns "will this customer buy this product soon?" from past windows."""

    def fit(self, features: np.ndarray, bought: np.ndarray) -> None: ...
    def predict(self, features: np.ndarray) -> np.ndarray:
        """Probability (0 to 1) of a purchase for every row."""
        ...
