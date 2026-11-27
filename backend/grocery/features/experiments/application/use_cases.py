"""Use cases of the experiment planner."""

from grocery.features.experiments.domain import ab_test

CURVE_STEPS = 24


class PlanExperiment:
    def execute(self, baseline: float, lift: float, alpha: float, power: float) -> dict:
        per_group = ab_test.sample_size(baseline, lift, alpha, power)
        top = per_group * 2
        sizes = sorted(
            {max(round(top * step / CURVE_STEPS), 10) for step in range(1, CURVE_STEPS + 1)}
        )
        return {
            "per_group": per_group,
            "total": per_group * 2,
            "rate_a": baseline,
            "rate_b": baseline * (1 + lift),
            "curve": [
                {"per_group": n, "power": ab_test.power_at(baseline, lift, alpha, n)} for n in sizes
            ],
        }
