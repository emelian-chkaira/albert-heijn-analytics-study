import numpy as np
import pandas as pd
import pytest

from grocery.features.forecasting.domain.features import FEATURES, build_features
from grocery.features.forecasting.domain.metrics import error_metrics, split_by_time
from grocery.features.forecasting.domain.stock import assess_stock


@pytest.fixture
def counting_series():
    """One store, one product, 80 weeks; units equal the week number (0, 1, 2, ...).

    With this series every feature has an obvious correct value, so any
    off-by-one mistake (the classic way to leak the future) is visible.
    """
    weeks = pd.date_range("2025-01-06", periods=80, freq="7D")
    weekly = pd.DataFrame(
        {"store_id": 1, "product_id": 1, "week_start": weeks, "units": np.arange(80),
         "revenue": 0.0, "discount": 0.0}
    )  # fmt: skip
    promo = pd.DataFrame({"product_id": [1], "week_start": [weeks[70]], "discount": [0.2]})
    products = pd.DataFrame({"id": [1], "category": ["Dairy & eggs"], "base_price": [1.0]})
    features = build_features(weekly, promo, products)
    features["origin_index"] = (features["origin_week"] - weeks[0]).dt.days // 7
    return features, weeks


def test_history_features_only_use_the_past(counting_series):
    f, _ = counting_series
    assert (f["lag_0"] == f["origin_index"]).all()
    assert (f["lag_3"] == f["origin_index"] - 3).all()
    # Mean of the last four weeks t-3..t is t - 1.5.
    assert np.allclose(f["roll_mean_4"], f["origin_index"] - 1.5)


def test_target_is_h_weeks_ahead(counting_series):
    f, _ = counting_series
    known = f[f["y"].notna()]
    assert (known["y"] == known["origin_index"] + known["horizon"]).all()
    assert ((known["target_week"] - known["origin_week"]).dt.days == 7 * known["horizon"]).all()


def test_last_year_feature_points_52_weeks_before_the_target(counting_series):
    f, _ = counting_series
    known = f[f["units_last_year"].notna()]
    assert (known["units_last_year"] == known["origin_index"] + known["horizon"] - 52).all()


def test_planned_promo_is_attached_to_the_target_week(counting_series):
    f, weeks = counting_series
    assert (f.loc[f["target_week"] == weeks[70], "promo_target"] == 0.2).all()
    assert (f.loc[f["target_week"] != weeks[70], "promo_target"] == 0).all()


def test_serving_rows_exist_for_every_horizon(counting_series):
    f, _ = counting_series
    serving = f[f["origin_week"] == f["origin_week"].max()]
    assert sorted(serving["horizon"]) == [1, 2, 3, 4]
    assert serving["y"].isna().all()
    assert not serving[[c for c in FEATURES if c != "units_last_year"]].isna().any().any()


def test_time_split_keeps_the_test_period_out_of_training(counting_series):
    f, _ = counting_series
    train, test = split_by_time(f, test_weeks=12)
    assert train["target_week"].max() < test["target_week"].min()
    assert test["target_week"].nunique() == 12


def test_error_metrics():
    m = error_metrics(np.array([10, 20, 30]), np.array([12, 18, 36]))
    assert m["wape"] == pytest.approx(10 / 60)
    assert m["mae"] == pytest.approx(10 / 3)
    assert m["bias"] == pytest.approx(6 / 60)


def test_stock_status_rule():
    forecast = pd.DataFrame(
        {"store_id": 1, "product_id": [1, 1, 2, 2, 3, 3], "p50": [10, 10, 10, 10, 10, 10]}
    )
    stock = pd.DataFrame({"store_id": 1, "product_id": [1, 2, 3], "stock_on_hand": [5, 20, 60]})
    result = assess_stock(forecast, stock).set_index("product_id")
    # Forecast is 20 units over 4 weeks = 5 per week.
    assert result["weeks_of_cover"].tolist() == [1.0, 4.0, 12.0]
    assert result["status"].tolist() == ["stockout_risk", "ok", "overstock"]


def test_model_beats_every_baseline(pipeline_run):
    metrics = pd.read_sql(
        "select * from forecast_metrics where horizon = 0", pipeline_run["engine"]
    )
    wape = metrics.set_index("model")["wape"]
    assert wape["model"] < wape.drop("model").min()


def test_forecast_ranges_are_ordered(pipeline_run):
    fc = pd.read_sql("select * from forecasts", pipeline_run["engine"])
    run = pipeline_run["reports"]["run"]
    assert len(fc) == run["stores"] * run["products"] * 4
    assert (fc["p10"] <= fc["p50"]).all() and (fc["p50"] <= fc["p90"]).all()
    assert (fc["p10"] >= 0).all()
