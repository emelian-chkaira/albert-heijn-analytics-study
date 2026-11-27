"""Offline test of the cross-sell ranking."""

import numpy as np

from grocery.features.offers.domain.affinity import blend
from grocery.features.offers.domain.features import LABEL_WEEKS, Window

TOP_N = 3


def evaluate_ranking(window: Window, model_scores: np.ndarray, seed: int = 0) -> dict:
    """Recommend 3 products per customer and count the customers who bought one.

    ``window`` is cut 4 weeks before the end of the data, so the "future" is
    known. A hit = the customer bought at least one recommended product in those
    4 weeks. Only products outside the customer's current basket are eligible.
    This measures how well we predict organic interest; the effect of a discount
    itself needs an A/B test.

    ``model_scores`` come from a model trained on windows cut even earlier, so it
    has never seen the weeks it is judged on.
    """
    eligible, bought = window.eligible, window.bought_after
    # Judge only customers who came back and have at least 3 products to choose from.
    judged = window.visited_after & (eligible.sum(axis=1) >= TOP_N)

    shape = eligible.shape
    signals = window.signals
    strategies = {
        "model": model_scores,  # what the application uses
        "blend": blend(signals),  # the earlier hand-weighted mix of the three signals
        "own_history_only": signals["own_history"],
        "similar_products_only": signals["similar_products"],
        "segment_only": signals["segment"],
        "most_popular": np.broadcast_to((window.hist.recent_weeks_bought > 0).mean(axis=0), shape),
        "random": np.random.default_rng(seed).random(shape),
    }
    result = {"customers_judged": int(judged.sum()), "holdout_weeks": LABEL_WEEKS}
    for name, scores in strategies.items():
        ranked = np.where(eligible, scores, -np.inf)
        top = np.argsort(-ranked, axis=1)[:, :TOP_N]
        hits = np.take_along_axis(bought, top, axis=1).any(axis=1)
        result[f"hit_rate_{name}"] = float(hits[judged].mean())
    return result
