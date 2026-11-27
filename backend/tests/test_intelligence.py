"""The calculations behind the intelligence features, checked against known answers."""

import numpy as np
import pandas as pd
import pytest

from grocery.features.analyst.infrastructure.claude import ClaudePlanner
from grocery.features.kpis.domain.status import status
from grocery.features.lab.domain import retail
from grocery.features.outlook.domain.quarters import quarterly_table
from grocery.features.outlook.domain.series import build_series
from grocery.features.warehouse.domain import marts


def test_elasticity_recovers_a_known_value():
    rng = np.random.default_rng(0)
    price = rng.choice([1.0, 0.9, 0.8], 600)
    unit = rng.integers(0, 5, 600)
    units = (100 * (unit + 1)) * price**-2.0 * rng.lognormal(0, 0.05, 600)
    found = retail.elasticity(pd.DataFrame({"unit": unit, "price": price, "units": units}))
    assert found["elasticity"] == pytest.approx(-2.0, abs=0.1)
    assert found["ci_low"] < -2.0 < found["ci_high"]


def test_elasticity_needs_price_changes():
    flat = pd.DataFrame({"unit": [1] * 100, "price": [2.0] * 100, "units": range(1, 101)})
    assert retail.elasticity(flat) is None


def test_abc_xyz():
    weekly = pd.DataFrame({
        "product": ["big"] * 4 + ["small"] * 4,
        "week": [1, 2, 3, 4] * 2,
        "units": [100, 100, 100, 100, 1, 20, 1, 20],
        "revenue": [900] * 4 + [20] * 4,
    })
    out = retail.abc_xyz(weekly).set_index("product")
    assert (out.loc["big", "abc"], out.loc["big", "xyz"]) == ("A", "X")
    assert out.loc["small", "xyz"] == "Z"


def test_quarter_growth_skips_incomplete_quarters():
    values = pd.DataFrame({"quarter": ["2025Q1", "2025Q2", "2025Q3"], "value": [100, 110, 50]})
    rows = quarterly_table(values, "2025-01-01", "2025-08-01")
    assert rows[1]["qoq_pct"] == 10.0
    assert rows[2]["complete"] is False and rows[2]["qoq_pct"] is None


def test_series_drops_half_months():
    dates = pd.date_range("2024-11-11", "2026-11-08")
    series, notes = build_series(pd.DataFrame({"date": dates, "value": 1.0}), "month")
    assert str(series.index[0]) == "2024-12" and str(series.index[-1]) == "2026-10"
    assert len(notes) == 2


def test_status():
    assert status(105, 100, "up") == "on_track"
    assert status(97, 100, "up") == "at_risk"
    assert status(80, 100, "up") == "off_track"
    assert status(103, 100, "down") == "at_risk"


def test_customer_features_stop_at_the_cutoff():
    """A purchase after the cut-off must change 'lapsed' and nothing else."""
    def lines(extra: bool) -> pd.DataFrame:
        dates = ["2026-04-20", "2026-04-27", "2026-01-05"] + (["2026-06-29"] if extra else [])
        n = len(dates)
        ids = [1, 1, 2] + ([1] if extra else [])
        return pd.DataFrame({
            "date": pd.to_datetime(dates), "customer_id": ids, "basket_id": range(n),
            "branch": "A", "catchment": "family", "product": "milk", "category": "Dairy",
            "tier": "standard", "quantity": 1, "revenue": 2.0, "margin": 0.5,
            "on_promo": False,
        })

    segments = pd.DataFrame({"customer_id": [1, 2], "segment": ["x", "y"]})
    # Give both runs the same last day, so they share the cut-off.
    anchor = lines(False).iloc[[2]].assign(date=pd.Timestamp("2026-06-29"), customer_id=3)
    without = marts.customers(pd.concat([lines(False), anchor]), segments).set_index("customer_id")
    with_ = marts.customers(pd.concat([lines(True), anchor]), segments).set_index("customer_id")
    assert without.loc[1, "lapsed"] == "yes" and with_.loc[1, "lapsed"] == "no"
    assert pd.isna(without.loc[2, "lapsed"])  # had already stopped: not a prediction
    same = [c for c in without.columns if c != "lapsed"]
    pd.testing.assert_series_equal(without.loc[1, same], with_.loc[1, same])


class _Block:
    def __init__(self, **fields):
        self.__dict__.update(fields)


class _FakeStream:
    def __init__(self, response):
        self.response = response

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False

    def get_final_message(self):
        return self.response


def test_claude_planner_sends_the_expected_request():
    sent = {}
    response = _Block(stop_reason="tool_use", content=[
        _Block(type="tool_use", id="t1", name="run_sql", input={"query": "SELECT 1"})])

    def stream(**kwargs):
        sent.update(kwargs)
        return _FakeStream(response)

    client = _Block(beta=_Block(messages=_Block(stream=stream)))
    turn = ClaudePlanner("unused", "claude-opus-5-5", "medium", client).next_turn(
        "system", [{"role": "user", "content": "hi"}], [])
    assert turn.tool_calls[0].name == "run_sql"
    assert sent["model"] == "claude-opus-5-5"
    assert sent["thinking"] == {"type": "adaptive"}
    assert sent["fallbacks"] == "default"
