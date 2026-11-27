"""Rolling-origin evaluation: every model only ever sees data before what it predicts.

A "model" is any function (history, horizon, season) -> predictions, or None when
it cannot handle the series. The functions themselves are passed in, so this file
needs no modelling library.
"""

from collections.abc import Callable, Mapping
from dataclasses import dataclass

import numpy as np
import pandas as pd

Model = Callable[[pd.Series, int, int], np.ndarray | None]
ENSEMBLE = "ensemble"


@dataclass
class Evaluation:
    errors: dict[str, np.ndarray]  # model -> (folds, steps) of actual minus predicted
    scores: dict[str, dict]
    members: list[str]  # the models the ensemble averages


def score(errors: np.ndarray, actuals: np.ndarray, scale: float) -> dict:
    total = np.abs(actuals).sum()
    return {
        "mase": float(np.mean(np.abs(errors)) / scale),
        "mae": float(np.mean(np.abs(errors))),
        "rmse": float(np.sqrt(np.mean(errors**2))),
        "wape_pct": float(np.abs(errors).sum() / total * 100) if total else None,
    }


def evaluate(
    series: pd.Series, horizon: int, season: int, models: Mapping[str, Model], max_folds: int = 5
) -> Evaluation:
    steps = max(1, min(horizon, len(series) // 5))
    min_train = max(8, len(series) // 2)
    folds = max(1, min(max_folds, len(series) - min_train - steps + 1))
    stride = max(1, min(steps, (len(series) - min_train - steps) // max(folds - 1, 1)))
    origins = sorted(
        o for o in (len(series) - steps - i * stride for i in range(folds)) if o >= min_train
    )

    actuals = np.array([series.iloc[o : o + steps].to_numpy() for o in origins])
    errors: dict[str, np.ndarray] = {}
    for name, model in models.items():
        predictions = [model(series.iloc[:o], steps, season) for o in origins]
        if all(p is not None for p in predictions):
            errors[name] = actuals - np.array(predictions)

    # MASE scales errors by how much the series moves from one season (or step) to the next.
    lag = season if len(series) > 2 * season else 1
    values = series.to_numpy()
    scale = float(np.mean(np.abs(values[lag:] - values[:-lag]))) or 1.0
    scores = {name: score(e, actuals, scale) for name, e in errors.items()}

    members = sorted(scores, key=lambda n: scores[n]["mase"])[:3]
    if len(members) > 1:
        errors[ENSEMBLE] = np.mean([errors[n] for n in members], axis=0)
        scores[ENSEMBLE] = score(errors[ENSEMBLE], actuals, scale)
    return Evaluation(errors, scores, members)
