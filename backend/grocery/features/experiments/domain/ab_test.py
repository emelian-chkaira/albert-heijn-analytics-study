"""A/B testing two shares: how many shoppers, and what chance alone can do.

Group A sees nothing new, group B gets the offer. We compare the share of each
group that buys the product, with a two-sided two-proportion z-test.
"""

from math import ceil, sqrt
from statistics import NormalDist

import numpy as np

from grocery.shared.errors import InvalidRequestError

_NORMAL = NormalDist()
HISTOGRAM_BINS = 25


def _shares(baseline: float, lift: float) -> tuple[float, float]:
    """The share who buy without (A) and with (B) a relative ``lift``."""
    other = baseline * (1 + lift)
    if not (0 < baseline < 1 and 0 < other < 1):
        raise InvalidRequestError("Both shares must stay between 0% and 100%")
    return baseline, other


def _spreads(p_a: float, p_b: float) -> tuple[float, float]:
    """Standard deviation of the difference (per shopper) if nothing differs, and if it does."""
    pooled = (p_a + p_b) / 2
    return sqrt(2 * pooled * (1 - pooled)), sqrt(p_a * (1 - p_a) + p_b * (1 - p_b))


def sample_size(baseline: float, lift: float, alpha: float, power: float) -> int:
    """Shoppers needed in EACH group to notice this lift with the wanted power."""
    p_a, p_b = _shares(baseline, lift)
    if p_a == p_b:
        raise InvalidRequestError("There is no effect to look for: choose a lift above 0%")
    null, alternative = _spreads(p_a, p_b)
    needed = _NORMAL.inv_cdf(1 - alpha / 2) * null + _NORMAL.inv_cdf(power) * alternative
    return ceil((needed / (p_b - p_a)) ** 2)


def power_at(baseline: float, lift: float, alpha: float, per_group: int) -> float:
    """Chance that a test with ``per_group`` shoppers finds the lift."""
    p_a, p_b = _shares(baseline, lift)
    null, alternative = _spreads(p_a, p_b)
    critical = _NORMAL.inv_cdf(1 - alpha / 2)
    return _NORMAL.cdf((abs(p_b - p_a) * sqrt(per_group) - critical * null) / alternative)


def _z(buyers_a, buyers_b, n):
    """Pooled z statistic; 0 where nobody (or everybody) bought and nothing can be said."""
    pooled = (buyers_a + buyers_b) / (2 * n)
    error = np.sqrt(2 * pooled * (1 - pooled) / n)
    difference = (buyers_b - buyers_a) / n
    return np.divide(difference, error, out=np.zeros_like(error), where=error > 0)


def simulate(
    baseline: float, lift: float, alpha: float, per_group: int, runs: int, looks: int, seed: int
) -> dict:
    """Run the same experiment ``runs`` times with made-up shoppers whose truth we know.

    ``looks`` is how often somebody checks the result while it runs. Stopping at the
    first "significant" check is the classic mistake called peeking.
    """
    p_a, p_b = _shares(baseline, lift)
    looks = min(looks, per_group)
    seen = np.linspace(0, per_group, looks + 1).astype(int)[1:]
    arrivals = np.diff(seen, prepend=0)
    rng = np.random.default_rng(seed)
    buyers_a = rng.binomial(arrivals, p_a, size=(runs, looks)).cumsum(axis=1)
    buyers_b = rng.binomial(arrivals, p_b, size=(runs, looks)).cumsum(axis=1)

    critical = _NORMAL.inv_cdf(1 - alpha / 2)
    significant = np.abs(_z(buyers_a, buyers_b, seen)) > critical
    at_end = significant[:, -1]

    rate_a, rate_b = buyers_a[:, -1] / per_group, buyers_b[:, -1] / per_group
    differences = rate_b - rate_a
    counts, edges = np.histogram(differences, bins=HISTOGRAM_BINS)
    found, _ = np.histogram(differences[at_end], bins=edges)

    # The first run, as one experiment a person might actually have done.
    a, b = float(rate_a[0]), float(rate_b[0])
    z = float(_z(buyers_a[:1, -1], buyers_b[:1, -1], per_group)[0])
    margin = critical * sqrt((a * (1 - a) + b * (1 - b)) / per_group)
    return {
        "example": {
            "rate_a": a,
            "rate_b": b,
            "difference": b - a,
            "low": b - a - margin,
            "high": b - a + margin,
            "p_value": 2 * (1 - _NORMAL.cdf(abs(z))),
            "significant": bool(at_end[0]),
        },
        "true_difference": p_b - p_a,
        "significant_share": float(at_end.mean()),
        "peeking_share": float(significant.any(axis=1).mean()),
        "looks": looks,
        "histogram": [
            {
                "difference": float((edges[i] + edges[i + 1]) / 2),
                "significant": int(found[i]),
                "not_significant": int(counts[i] - found[i]),
            }
            for i in range(len(counts))
        ],
    }
