"""Turn daily totals into a regular, complete time series."""

from dataclasses import dataclass

import pandas as pd

from grocery.shared.errors import InvalidRequestError


@dataclass(frozen=True)
class Grain:
    alias: str  # pandas period alias
    season: int  # observations per seasonal cycle
    default_horizon: int


MAX_DAYS = 365

GRAINS = {
    "day": Grain("D", 7, 28),
    "week": Grain("W", 52, 13),
    "month": Grain("M", 12, 3),
}


def build_series(daily: pd.DataFrame, grain: str) -> tuple[pd.Series, list[str]]:
    """``daily`` has the columns date and value. Incomplete first/last periods are dropped."""
    if grain not in GRAINS:
        raise InvalidRequestError(f"grain must be one of: {', '.join(GRAINS)}")
    data = daily.dropna()
    if data.empty:
        raise InvalidRequestError("No data to forecast")
    dates = pd.to_datetime(data["date"])
    series = data.groupby(dates.dt.to_period(GRAINS[grain].alias))["value"].sum().astype(float)
    full = pd.period_range(series.index.min(), series.index.max(), freq=series.index.freq)
    notes = []
    if gaps := len(full) - len(series):
        notes.append(f"{gaps} period(s) without sales were counted as zero")
    series = series.reindex(full, fill_value=0.0)

    if grain == "day" and len(series) > MAX_DAYS:
        notes.append(f"Used the most recent {MAX_DAYS} days")
        series = series.iloc[-MAX_DAYS:]

    # A half-covered period at either end would look like a collapse.
    if grain != "day":
        if dates.min().normalize() > series.index[0].start_time:
            notes.append(f"Left out the incomplete first {grain}")
            series = series.iloc[1:]
        if len(series) and dates.max().normalize() < series.index[-1].end_time.normalize():
            notes.append(f"Left out the incomplete last {grain}")
            series = series.iloc[:-1]
    if len(series) < 12:
        raise InvalidRequestError(f"Need at least 12 complete {grain}s of history to forecast")
    return series, notes
