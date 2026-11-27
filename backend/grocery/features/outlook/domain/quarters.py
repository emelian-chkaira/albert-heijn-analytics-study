"""Quarterly performance: growth against the last quarter and the same quarter last year."""

import pandas as pd

from grocery.shared.errors import InvalidRequestError


def change_pct(current: float, base: float | None) -> float | None:
    if base is None or pd.isna(base) or base == 0:
        return None
    return round((current - base) / abs(base) * 100, 2)


def quarter_coverage(first_day: pd.Timestamp, last_day: pd.Timestamp, quarter: pd.Period) -> float:
    """Share of the quarter's days that fall inside the data."""
    start, end = quarter.start_time, quarter.end_time.normalize()
    covered = (min(end, last_day) - max(start, first_day)).days + 1
    return max(covered, 0) / ((end - start).days + 1)


def quarterly_table(values: pd.DataFrame, first_day, last_day) -> list[dict]:
    """``values`` has the columns quarter (like 2026Q1) and value."""
    if values.empty:
        raise InvalidRequestError("No data to analyse")
    first_day, last_day = pd.Timestamp(first_day), pd.Timestamp(last_day)
    totals = {pd.Period(q, "Q"): float(v) for q, v in zip(values["quarter"], values["value"],
                                                           strict=True)}
    complete = {q: quarter_coverage(first_day, last_day, q) >= 1 for q in totals}
    rows = []
    for quarter in sorted(totals):
        value = totals[quarter]
        whole = complete[quarter]

        def prior(offset: int, quarter=quarter) -> float | None:
            other = quarter - offset
            return totals[other] if complete.get(other) else None

        rows.append({
            "quarter": str(quarter),
            "value": round(value, 2),
            "qoq_pct": change_pct(value, prior(1)) if whole else None,
            "yoy_pct": change_pct(value, prior(4)) if whole else None,
            "complete": whole,
            "days_covered_pct": round(quarter_coverage(first_day, last_day, quarter) * 100),
        })
    return rows


def project_quarters(
    daily: pd.DataFrame, weekly_forecast: list[dict], count: int = 2
) -> list[dict]:
    """Expected totals for the quarter in progress and the ones after it.

    Actual days are added up as they are; later days take a seventh of their
    week's forecast. The range simply adds the weekly ranges, which overstates
    uncertainty, so read it as a cautious range.
    """
    last_day = pd.to_datetime(daily["date"]).max().normalize()
    parts = []
    for week in weekly_forecast:
        start = pd.Timestamp(week["period"])
        for offset in range(7):
            parts.append({
                "date": start + pd.Timedelta(days=offset),
                **{k: week[k] / 7 for k in ("value", "low_80", "high_80")},
            })
    future = pd.DataFrame(parts)
    future = future[future["date"] > last_day]
    current = (last_day + pd.Timedelta(days=1)).to_period("Q")

    out = []
    for quarter in (current + i for i in range(count)):
        in_quarter = daily[pd.to_datetime(daily["date"]).dt.to_period("Q") == quarter]
        actual = float(in_quarter["value"].sum())
        ahead = future[future["date"].dt.to_period("Q") == quarter]
        needed = (quarter.end_time.normalize() - max(quarter.start_time, last_day)).days
        needed += 1 if quarter.start_time > last_day else 0
        if len(ahead) < needed:  # the forecast does not reach the end of this quarter
            break
        # A week that started before the data ended is already part of the actuals.
        out.append({
            "quarter": str(quarter),
            "actual_to_date": round(actual, 2),
            "expected": round(actual + float(ahead["value"].sum()), 2),
            "low": round(actual + float(ahead["low_80"].sum()), 2),
            "high": round(actual + float(ahead["high_80"].sum()), 2),
        })
    return out
