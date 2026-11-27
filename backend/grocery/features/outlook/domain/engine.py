"""Backtest all models, pick the best, and attach intervals sized from its past errors."""

from collections.abc import Mapping

import numpy as np
import pandas as pd

from grocery.features.outlook.domain.backtest import ENSEMBLE, Model, evaluate
from grocery.features.outlook.domain.series import GRAINS, build_series
from grocery.shared.errors import InvalidRequestError

MAX_HORIZON = 60
LEVELS = (0.8, 0.95)


def half_widths(errors: np.ndarray, horizon: int, level: float) -> np.ndarray:
    """Empirical (conformal-style) interval widths from backtest errors.

    Errors are divided by sqrt(step) before pooling and multiplied back after, so
    uncertainty grows with distance, including beyond the tested steps.
    """
    steps = np.sqrt(np.arange(1, errors.shape[1] + 1))
    pooled = np.abs(errors / steps).ravel()
    quantile = min(1.0, np.ceil((len(pooled) + 1) * level) / len(pooled))
    base = np.quantile(pooled, quantile, method="higher")
    return base * np.sqrt(np.arange(1, horizon + 1))


def anomalies(series: pd.Series, season: int) -> list[dict]:
    """Periods far from a centred rolling median (robust z-score)."""
    residual = series - series.rolling(min(season, 12) + 1, center=True, min_periods=3).median()
    mad = float((residual - residual.median()).abs().median()) * 1.4826
    if not mad:
        return []
    flagged = residual[residual.abs() > 3.5 * mad]
    return [{"period": str(p), "value": float(series[p])} for p in flagged.index[-5:]]


def label(period: pd.Period) -> str:
    """The first day of the period, which reads better than pandas' week ranges."""
    return str(period.start_time.date()) if period.freqstr.startswith("W") else str(period)


def forecast(
    daily: pd.DataFrame, grain: str, horizon: int | None, models: Mapping[str, Model]
) -> dict:
    series, notes = build_series(daily, grain)
    config = GRAINS[grain]
    horizon = horizon or config.default_horizon
    if not 1 <= horizon <= MAX_HORIZON:
        raise InvalidRequestError(f"horizon must be between 1 and {MAX_HORIZON}")

    evaluation = evaluate(series, horizon, config.season, models)
    scores = evaluation.scores
    ranked = sorted(scores, key=lambda n: scores[n]["mase"])
    chosen, predicted = None, None
    for name in ranked:
        members = evaluation.members if name == ENSEMBLE else [name]
        outputs = [models[m](series, horizon, config.season) for m in members]
        if all(o is not None for o in outputs):
            chosen, predicted = name, np.mean(outputs, axis=0)
            break
    if chosen is None:
        raise InvalidRequestError("No model could be fitted to this series")

    predicted = np.maximum(predicted, 0)
    widths = {lv: half_widths(evaluation.errors[chosen], horizon, lv) for lv in LEVELS}
    future = pd.period_range(series.index[-1] + 1, periods=horizon, freq=series.index.freq)
    rows = []
    for i, period in enumerate(future):
        row = {"period": label(period), "value": float(predicted[i])}
        for lv in LEVELS:
            tag = int(lv * 100)
            row[f"low_{tag}"] = float(max(predicted[i] - widths[lv][i], 0))
            row[f"high_{tag}"] = float(predicted[i] + widths[lv][i])
        rows.append(row)

    naive = scores.get("naive", {}).get("mase")
    skill = round((1 - scores[chosen]["mase"] / naive) * 100, 1) if naive else None
    folds, tested = evaluation.errors[chosen].shape
    if horizon > tested:
        notes.append(f"Only {tested} steps ahead were tested; later ranges are extrapolated")
    if len(series) < 2 * config.season:
        notes.append("Less than two full seasonal cycles: the yearly pattern is unreliable")
    notes.append("The same backtest chose the model, so its error is slightly optimistic")

    return {
        "grain": grain,
        "model": chosen,
        "ensemble_members": evaluation.members if chosen == ENSEMBLE else [],
        "accuracy": scores[chosen],
        "skill_vs_naive_pct": skill,
        "backtest": {"folds": folds, "steps_per_fold": tested},
        "leaderboard": [{"model": n, **scores[n]} for n in ranked],
        "history": [{"period": label(p), "value": float(v)} for p, v in series.items()],
        "forecast": rows,
        "total": float(predicted.sum()),
        "anomalies": [
            {"period": a["period"], "value": a["value"]} for a in anomalies(series, config.season)
        ],
        "notes": notes,
    }
