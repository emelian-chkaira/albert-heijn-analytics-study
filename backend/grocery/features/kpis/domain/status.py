"""Is a measure meeting its target? Pure arithmetic."""

AT_RISK_MARGIN = 0.05  # within 5% on the wrong side of the target


def status(actual: float | None, target: float, direction: str) -> str:
    """``direction`` is "up" when higher is better, "down" when lower is better."""
    if actual is None:
        return "no_data"
    gap = (actual - target) if direction == "up" else (target - actual)
    if gap >= 0:
        return "on_track"
    return "at_risk" if abs(gap) <= abs(target) * AT_RISK_MARGIN else "off_track"


def starting_target(history: list[float], direction: str, ambition: float = 0.03) -> float:
    """A first target to edit: the average of the history, a little better."""
    average = sum(history) / len(history)
    factor = 1 + ambition if direction == "up" else 1 - ambition
    return round(average * factor, 2)
