"""Adapter: stock levels. Simulated, because there is no warehouse system here."""

import numpy as np
import pandas as pd


class SimulatedStock:
    """Each store-product holds between about 1 and 10 weeks of recent demand."""

    def __init__(self, seed: int = 7) -> None:
        self._seed = seed

    def stock_on_hand(self, recent_demand: pd.DataFrame) -> pd.DataFrame:
        rng = np.random.default_rng(self._seed)
        cover_weeks = rng.lognormal(np.log(3.5), 0.6, len(recent_demand))
        out = recent_demand[["store_id", "product_id"]].copy()
        out["stock_on_hand"] = np.ceil(recent_demand["recent_weekly"] * cover_weeks).astype(int)
        return out
