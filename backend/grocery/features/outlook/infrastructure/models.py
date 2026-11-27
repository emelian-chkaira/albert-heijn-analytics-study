"""Forecasting models behind one signature: (history, horizon, season) -> predictions."""

import warnings
from collections.abc import Callable

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.linear_model import RidgeCV
from statsmodels.tsa.forecasting.theta import ThetaModel
from statsmodels.tsa.holtwinters import ExponentialSmoothing
from statsmodels.tsa.statespace.sarimax import SARIMAX


def naive(y: pd.Series, horizon: int, season: int) -> np.ndarray:
    return np.repeat(y.iloc[-1], horizon)


def seasonal_naive(y: pd.Series, horizon: int, season: int) -> np.ndarray:
    return np.resize(y.to_numpy()[-season:], horizon)


def drift(y: pd.Series, horizon: int, season: int) -> np.ndarray:
    slope = (y.iloc[-1] - y.iloc[0]) / (len(y) - 1)
    return y.iloc[-1] + slope * np.arange(1, horizon + 1)


def exponential_smoothing(y: pd.Series, horizon: int, season: int) -> np.ndarray:
    seasonal = "add" if len(y) >= 2 * season else None
    fit = ExponentialSmoothing(
        y.to_numpy(), trend="add", damped_trend=True, seasonal=seasonal,
        seasonal_periods=season if seasonal else None, initialization_method="estimated",
    ).fit()
    return np.asarray(fit.forecast(horizon))


def sarima(y: pd.Series, horizon: int, season: int) -> np.ndarray:
    """Pick the order with the lowest AIC from a small grid."""
    seasonal_orders = [(0, 0, 0, 0)]
    if season <= 12 and len(y) >= 2 * season + 6:
        seasonal_orders += [(1, 0, 0, season), (0, 1, 1, season)]
    best = None
    for order in [(1, 1, 1), (0, 1, 1), (1, 0, 0), (2, 1, 0)]:
        for seasonal_order in seasonal_orders:
            fit = SARIMAX(
                y.to_numpy(), order=order, seasonal_order=seasonal_order, trend="c",
                enforce_stationarity=False, enforce_invertibility=False,
            ).fit(disp=False, maxiter=100)
            if np.isfinite(fit.aic) and (best is None or fit.aic < best.aic):
                best = fit
    if best is None:
        raise ValueError("SARIMA did not converge")
    return np.asarray(best.forecast(horizon))


def theta(y: pd.Series, horizon: int, season: int) -> np.ndarray:
    seasonal = len(y) >= 2 * season
    fit = ThetaModel(
        y.to_numpy(), period=season if seasonal else 1, deseasonalize=seasonal, method="additive"
    ).fit()
    return np.asarray(fit.forecast(horizon))


def _features(history: list[float], position: int, lags: list[int], season: int) -> list[float]:
    angle = 2 * np.pi * (position % season) / season
    return [
        *(history[-lag] for lag in lags), float(np.mean(history[-3:])),
        np.sin(angle), np.cos(angle), np.sin(2 * angle), np.cos(2 * angle),
    ]


def _autoregressive(estimator, y: pd.Series, horizon: int, season: int) -> np.ndarray:
    """Recursive machine-learning forecast on step-to-step changes, so trends can continue."""
    diffs = list(np.diff(y.to_numpy(float)))
    lags = [1, 2, 3] + ([season] if len(diffs) >= season + 12 else [])
    lags = sorted(set(lags))
    start = max(max(lags), 3)
    x = [_features(diffs[:t], t, lags, season) for t in range(start, len(diffs))]
    estimator.fit(np.array(x), np.array(diffs[start:]))
    history = diffs.copy()
    for _ in range(horizon):
        row = np.array([_features(history, len(history), lags, season)])
        history.append(float(estimator.predict(row)[0]))
    return y.iloc[-1] + np.cumsum(history[len(diffs):])


def ridge_lags(y: pd.Series, horizon: int, season: int) -> np.ndarray:
    return _autoregressive(RidgeCV(alphas=np.logspace(-2, 6, 25)), y, horizon, season)


def gradient_boosting(y: pd.Series, horizon: int, season: int) -> np.ndarray:
    estimator = HistGradientBoostingRegressor(
        max_depth=3, learning_rate=0.05, max_iter=150, min_samples_leaf=5, random_state=0
    )
    return _autoregressive(estimator, y, horizon, season)


def _guarded(run: Callable, min_history: Callable[[int], int]):
    """Return None, not an error, when a model cannot handle a series."""

    def model(y: pd.Series, horizon: int, season: int) -> np.ndarray | None:
        if len(y) < min_history(season):
            return None
        try:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                predicted = np.asarray(run(y, horizon, season), dtype=float)
        except (ValueError, np.linalg.LinAlgError, IndexError):
            return None
        return predicted if np.isfinite(predicted).all() else None

    return model


MODELS = {
    "naive": _guarded(naive, lambda s: 2),
    "seasonal_naive": _guarded(seasonal_naive, lambda s: s),
    "drift": _guarded(drift, lambda s: 3),
    "exponential_smoothing": _guarded(exponential_smoothing, lambda s: 10),
    "sarima": _guarded(sarima, lambda s: 18),
    "theta": _guarded(theta, lambda s: 8),
    "ridge_lags": _guarded(ridge_lags, lambda s: 18),
    "gradient_boosting": _guarded(gradient_boosting, lambda s: 36),
}
