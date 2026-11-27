"""Use cases of the forecasting feature.

Each class does one job, receives the ports it needs in ``__init__`` (dependency
injection) and has one public method, ``execute``. None of them knows which
database, model library or file format is behind the ports.
"""

from collections.abc import Callable
from dataclasses import dataclass

import pandas as pd

from grocery.features.forecasting.application.ports import (
    DemandModel,
    ForecastQueries,
    ModelStore,
    StockSource,
)
from grocery.features.forecasting.domain import metrics
from grocery.features.forecasting.domain.features import build_features
from grocery.features.forecasting.domain.stock import assess_stock, recent_weekly_demand

ModelFactory = Callable[[], DemandModel]


@dataclass(frozen=True)
class BacktestResult:
    metrics: pd.DataFrame  # model, horizon, wape, mae, bias
    report: dict  # split sizes, range coverage, feature importance


class BacktestForecast:
    """Measure the model on the last 12 weeks, next to simple baselines."""

    def __init__(self, new_model: ModelFactory) -> None:
        self._new_model = new_model

    def execute(self, features: pd.DataFrame) -> BacktestResult:
        train, test = metrics.split_by_time(features)
        model = self._new_model().fit(train)
        predicted = model.predict(test)

        candidates = {"model": predicted["p50"], **metrics.baselines(test)}
        inside = (test["y"] >= predicted["p10"]) & (test["y"] <= predicted["p90"])
        report = {
            "train_rows": int(len(train)),
            "test_rows": int(len(test)),
            "test_start": str(test["target_week"].min().date()),
            "test_end": str(test["target_week"].max().date()),
            "interval_target": 0.8,
            "interval_coverage": float(inside.mean()),
            "feature_importance": model.feature_importance(test),
        }
        return BacktestResult(metrics.score_table(test, candidates), report)


class TrainAndForecast:
    """Train on all history, forecast the next four weeks, keep the model."""

    def __init__(self, new_model: ModelFactory, store: ModelStore) -> None:
        self._new_model = new_model
        self._store = store

    def execute(self, features: pd.DataFrame) -> pd.DataFrame:
        labelled = features[features["y"].notna()]
        serving = features[features["origin_week"] == features["origin_week"].max()]
        serving = serving.reset_index(drop=True)
        model = self._new_model().fit(labelled)
        self._store.save(model, serving)

        forecast = pd.concat(
            [serving[["store_id", "product_id", "horizon"]], model.predict(serving)], axis=1
        )
        forecast["week_start"] = serving["target_week"]
        return forecast


class AssessStockRisk:
    """Flag store-products that will run out or are overstocked."""

    def __init__(self, stock: StockSource) -> None:
        self._stock = stock

    def execute(self, forecast: pd.DataFrame, weekly: pd.DataFrame) -> pd.DataFrame:
        stock = self._stock.stock_on_hand(recent_weekly_demand(weekly))
        return assess_stock(forecast, stock)


class SimulatePromotion:
    """What-if: demand for one store and product with a discount in all four weeks."""

    def __init__(self, store: ModelStore, queries: ForecastQueries) -> None:
        self._store = store
        self._queries = queries

    def execute(self, store_id: int, product_id: int, discount: float) -> dict:
        price = self._queries.product_price(store_id, product_id)  # raises NotFoundError
        model, serving = self._store.load()  # raises NotReadyError
        rows = serving[(serving["store_id"] == store_id) & (serving["product_id"] == product_id)]
        rows = rows.sort_values("horizon")
        baseline = model.predict(rows)["p50"].to_numpy()
        scenario = model.predict(rows.assign(promo_target=discount))["p50"].to_numpy()
        return {
            "points": [
                {"week_start": week.date(), "baseline": float(b), "scenario": float(s)}
                for week, b, s in zip(rows["target_week"], baseline, scenario, strict=True)
            ],
            "baseline_units": float(baseline.sum()),
            "scenario_units": float(scenario.sum()),
            "uplift": float(scenario.sum() / baseline.sum() - 1) if baseline.sum() else 0.0,
            "baseline_revenue": float(baseline.sum() * price),
            "scenario_revenue": float(scenario.sum() * price * (1 - discount)),
        }


__all__ = [
    "AssessStockRisk", "BacktestForecast", "BacktestResult", "SimulatePromotion",
    "TrainAndForecast", "build_features",
]  # fmt: skip
