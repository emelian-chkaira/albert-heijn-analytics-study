"""How forecast quality is measured, and the simple methods the model must beat."""

import numpy as np
import pandas as pd

TEST_WEEKS = 12


def error_metrics(actual, predicted) -> dict[str, float]:
    """WAPE: total absolute error as a share of total sales. Bias: over/under-forecast."""
    actual = np.asarray(actual, dtype=float)
    predicted = np.asarray(predicted, dtype=float)
    total = actual.sum()
    return {
        "wape": float(np.abs(actual - predicted).sum() / total),
        "mae": float(np.abs(actual - predicted).mean()),
        "bias": float((predicted - actual).sum() / total),
    }


def split_by_time(features: pd.DataFrame, test_weeks: int = TEST_WEEKS):
    """Train on the past, test on the last ``test_weeks`` weeks.

    The split is by target week: no training row has an answer inside the test
    period. A random split would let the model peek at the future.
    """
    labelled = features[features["y"].notna()]
    test_start = labelled["target_week"].max() - pd.Timedelta(weeks=test_weeks - 1)
    train = labelled[labelled["target_week"] < test_start]
    test = labelled[labelled["target_week"] >= test_start]
    return train, test


def baselines(test: pd.DataFrame) -> dict[str, pd.Series]:
    """Forecasts a planner could make in a spreadsheet."""
    return {
        "naive_last_week": test["lag_0"],
        "moving_average_4w": test["roll_mean_4"],
        "same_week_last_year": test["units_last_year"].fillna(test["roll_mean_4"]),
    }


def score_table(test: pd.DataFrame, candidates: dict[str, pd.Series]) -> pd.DataFrame:
    """Error of every candidate, overall (horizon 0) and per horizon."""
    rows = []
    for name, values in candidates.items():
        rows.append({"model": name, "horizon": 0, **error_metrics(test["y"], values)})
        for horizon, index in test.groupby("horizon").groups.items():
            rows.append(
                {"model": name, "horizon": int(horizon),
                 **error_metrics(test.loc[index, "y"], values[index])}
            )  # fmt: skip
    return pd.DataFrame(rows)
