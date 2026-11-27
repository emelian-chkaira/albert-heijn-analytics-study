"""Adapter: the demand model, built with scikit-learn.

Histogram gradient boosting (the LightGBM idea). One "global" model learns from
every store-product series at once, so a small store borrows strength from the
others. Three boosters are trained:

  * mean     Poisson loss    the point forecast (suited to counts)
  * p10/p90  quantile loss   an 80% prediction range
"""

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.inspection import permutation_importance

from grocery.features.forecasting.domain.features import CATEGORICAL, FEATURES


def _booster(loss: str, quantile: float | None = None) -> HistGradientBoostingRegressor:
    return HistGradientBoostingRegressor(
        loss=loss,
        quantile=quantile,
        max_iter=300,
        learning_rate=0.06,
        max_leaf_nodes=31,
        min_samples_leaf=20,
        l2_regularization=1.0,
        categorical_features=CATEGORICAL,
        random_state=0,
    )


class GradientBoostingDemandModel:
    def __init__(self) -> None:
        self._mean = _booster("poisson")
        self._low = _booster("quantile", 0.1)
        self._high = _booster("quantile", 0.9)

    def fit(self, train: pd.DataFrame) -> "GradientBoostingDemandModel":
        X, y = train[FEATURES], train["y"]
        for booster in (self._mean, self._low, self._high):
            booster.fit(X, y)
        return self

    def predict(self, rows: pd.DataFrame) -> pd.DataFrame:
        """Point forecast and range; the range is forced to contain the point."""
        X = rows[FEATURES]
        p50 = np.clip(self._mean.predict(X), 0, None)
        p10 = np.clip(np.minimum(self._low.predict(X), p50), 0, None)
        p90 = np.maximum(self._high.predict(X), p50)
        return pd.DataFrame({"p10": p10, "p50": p50, "p90": p90}, index=rows.index)

    def feature_importance(self, rows: pd.DataFrame) -> list[dict]:
        """Permutation importance: how much worse the model gets when one input is shuffled."""
        sample = rows.sample(min(len(rows), 4000), random_state=0)
        result = permutation_importance(
            self._mean, sample[FEATURES], sample["y"], n_repeats=3, random_state=0
        )
        order = np.argsort(result.importances_mean)[::-1]
        return [
            {"feature": FEATURES[i], "importance": float(result.importances_mean[i])} for i in order
        ]
