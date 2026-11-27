"""How much would this customer like this product? Three signals, blended."""

import numpy as np

from grocery.features.offers.domain.history import PurchaseHistory

WEIGHTS = {"own_history": 0.7, "similar_products": 0.2, "segment": 0.1}


def _row_minmax(a: np.ndarray) -> np.ndarray:
    lo, hi = a.min(axis=1, keepdims=True), a.max(axis=1, keepdims=True)
    return (a - lo) / (hi - lo + 1e-9)


def affinity_signals(hist: PurchaseHistory, segment_of: np.ndarray) -> dict[str, np.ndarray]:
    """Three views of affinity, each a (customers, products) matrix from 0 to 1.

      * own_history       how often they bought it in the past (it may have
                          dropped out of their basket since);
      * similar_products  item-to-item collaborative filtering: two products are
                          "correlated" when the same customers over-buy both; a
                          customer scores high on products correlated with what
                          they over-buy. Works for products they never bought;
      * segment           share of the customer's segment that buys the product.

    Also returns ``_z`` and ``_corr``, used to explain an offer in words.
    """
    # Share of the customer's purchase occasions per product. Shares (not counts)
    # remove "this customer simply shops a lot" from the comparison.
    share = np.sqrt(hist.weeks_bought / (hist.weeks_bought.sum(axis=1, keepdims=True) + 1e-9))
    z = (share - share.mean(axis=0)) / (share.std(axis=0) + 1e-9)
    corr = (z.T @ z) / len(z)
    np.fill_diagonal(corr, 0.0)

    buys = hist.recent_weeks_bought > 0
    segment_popularity = np.zeros(share.shape)
    for segment in np.unique(segment_of):
        members = segment_of == segment
        segment_popularity[members] = buys[members].mean(axis=0)
    return {
        "own_history": _row_minmax(np.log1p(hist.weeks_bought)),
        "similar_products": _row_minmax(z @ corr),
        "segment": segment_popularity,
        "_z": z,
        "_corr": corr,
    }


def blend(signals: dict[str, np.ndarray]) -> np.ndarray:
    return sum(weight * signals[name] for name, weight in WEIGHTS.items())
