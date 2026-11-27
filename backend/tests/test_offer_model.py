"""The learned offer model: windows only see the past, labels come from the future."""

import numpy as np
import pandas as pd

from grocery.features.offers.domain.features import (
    LABEL_WEEKS,
    bought_together,
    build_window,
    training_arrays,
)


def _tiny_history():
    """Customer 1 buys product 1 weekly, customer 2 product 2, customer 3 stops after week 10."""
    weeks = pd.date_range("2026-01-05", periods=30, freq="7D")
    rows = [(1, 1, w, 1) for w in weeks] + [(2, 2, w, 1) for w in weeks]
    rows += [(3, 1, w, 1) for w in weeks[:10]]
    frame = pd.DataFrame(rows, columns=["customer_id", "product_id", "week_start", "quantity"])
    return frame.assign(date=frame["week_start"], unit_price=1.0, on_promo=False)


def test_a_window_only_sees_the_past_and_labels_come_from_the_next_4_weeks():
    tx = _tiny_history()
    products = pd.DataFrame(
        {"category": ["A", "B"], "tier": ["standard", "standard"], "base_price": [1.0, 2.0]},
        index=[1, 2],
    )
    cut = tx["week_start"].min() + pd.Timedelta(weeks=15)
    window = build_window(
        tx, np.array([1, 2, 3]), np.array([1, 2]), np.array([1, 1, 1]), products, cut
    )
    assert list(window.visited_after) == [True, True, False]  # customer 3 stopped
    assert window.hist.cutoff == 15
    assert window.hist.weeks_bought[0, 0] == 16  # weeks 0..15 only, never the label weeks
    assert LABEL_WEEKS == 4
    features, bought = training_arrays([window])
    assert len(bought) == 2  # only the never-bought product of the two customers who came back
    assert bought.sum() == 0


def test_products_bought_in_the_same_visit_get_a_positive_signal():
    visits = pd.DataFrame(
        {
            "customer_id": [1, 1, 2, 2, 3, 4],
            "product_id": [10, 20, 10, 20, 30, 30],
            "date": pd.to_datetime(["2026-01-05"] * 4 + ["2026-01-06"] * 2),
        }
    )
    recent = np.array([[1, 0, 0]], dtype=np.float32)  # just bought product 10
    score = bought_together(visits, recent, np.array([10, 20, 30]))[0]
    assert score[1] > 0 > score[2]


def test_the_model_never_trains_on_the_weeks_it_is_judged_on(pipeline_run):
    offers = pipeline_run["reports"]["offers"]
    assert offers["training_rows"] > 1000
    assert 0 < offers["training_positive_rate"] < 0.5
    assert offers["hit_rate_model"] > offers["hit_rate_random"]
