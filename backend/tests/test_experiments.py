"""The experiment planner: textbook numbers, what simulation shows, and the API."""

import pytest

from grocery.features.experiments.domain import ab_test
from grocery.shared.errors import InvalidRequestError


def test_sample_size_matches_the_textbook_formula():
    # 10% against 12%, 5% significance, 80% power: about 3,841 per group.
    assert ab_test.sample_size(0.10, 0.20, 0.05, 0.80) == 3841
    assert ab_test.power_at(0.10, 0.20, 0.05, 3841) == pytest.approx(0.80, abs=0.001)
    # Half the effect needs about four times the shoppers.
    assert ab_test.sample_size(0.10, 0.10, 0.05, 0.80) > 3.8 * 3841


def test_an_impossible_experiment_is_refused():
    with pytest.raises(InvalidRequestError):
        ab_test.sample_size(0.10, 0.0, 0.05, 0.8)
    with pytest.raises(InvalidRequestError):
        ab_test.sample_size(0.60, 1.0, 0.05, 0.8)  # 120% of shoppers


def test_without_an_effect_about_alpha_of_experiments_cry_wolf_and_peeking_adds_more():
    out = ab_test.simulate(0.1, 0.0, 0.05, 4000, runs=4000, looks=10, seed=7)
    assert out["significant_share"] == pytest.approx(0.05, abs=0.015)
    assert out["peeking_share"] > 2.5 * out["significant_share"]
    assert sum(b["significant"] + b["not_significant"] for b in out["histogram"]) == 4000


def test_simulated_power_agrees_with_the_formula():
    out = ab_test.simulate(0.1, 0.2, 0.05, 3841, runs=4000, looks=1, seed=3)
    assert out["significant_share"] == pytest.approx(0.80, abs=0.025)
    example = out["example"]
    assert example["low"] < example["difference"] < example["high"]
    assert example["significant"] == (example["p_value"] < 0.05)


def test_the_api(client):
    baselines = client.get("/api/experiments/baselines").json()
    assert baselines["weekly_shoppers"] > 0
    assert all(0 < p["share"] < 1 for p in baselines["products"])

    size = client.post("/api/experiments/size", json={"baseline": 0.1, "lift": 0.2}).json()
    assert size["total"] == 2 * size["per_group"] and size["curve"][-1]["power"] > 0.9

    run = client.post("/api/experiments/simulate", json={"per_group": 500, "runs": 200})
    assert run.status_code == 200
    assert client.post("/api/experiments/size", json={"lift": 0}).status_code == 400
    assert client.post("/api/experiments/simulate", json={"runs": 10**7}).status_code == 422
