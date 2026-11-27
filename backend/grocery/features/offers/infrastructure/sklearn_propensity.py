"""Adapter: the purchase-propensity model, a gradient boosted classifier."""

import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier


class GradientBoostingPropensity:
    """Same algorithm family as the demand forecast (scikit-learn, LightGBM-like).

    ``class_weight`` is not used: we want honest probabilities ("12% chance"),
    and the ranking only needs their order.
    """

    def __init__(self, seed: int = 0) -> None:
        self._model = HistGradientBoostingClassifier(
            max_iter=150, learning_rate=0.08, max_leaf_nodes=15, min_samples_leaf=40,
            l2_regularization=1.0, random_state=seed,
        )  # fmt: skip

    def fit(self, features: np.ndarray, bought: np.ndarray) -> None:
        self._model.fit(features, bought)

    def predict(self, features: np.ndarray) -> np.ndarray:
        return self._model.predict_proba(features)[:, 1]
