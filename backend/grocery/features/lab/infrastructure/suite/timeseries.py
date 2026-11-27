"""Trend and seasonality decomposition."""

import pandas as pd
from statsmodels.tsa.seasonal import STL

from grocery.features.lab.domain.registry import analysis
from grocery.features.lab.infrastructure.suite.business import _daily
from grocery.features.lab.infrastructure.suite.params import DATE, VALUE
from grocery.features.warehouse.infrastructure.duck import Warehouse
from grocery.shared.artifacts import chart, result, table
from grocery.shared.errors import InvalidRequestError


@analysis(
    title="Trend and seasonality (STL)", category="Time series", dataset="sales_lines",
    description="Split a weekly series into trend, yearly pattern and remainder.",
    params=(DATE, VALUE),
    example={"date_column": "date", "value_column": "revenue"},
)
def decomposition(db: Warehouse, date_column: str, value_column: str) -> dict:
    daily = _daily(db, date_column, value_column)
    if daily.empty:
        raise InvalidRequestError("No data to analyse")
    series = daily.resample("W-SUN").sum()
    if daily.index.max() < series.index[-1]:
        series = series.iloc[:-1]
    if daily.index.min() > series.index[0] - pd.Timedelta(days=6):
        series = series.iloc[1:]
    if len(series) < 104 - 1:
        raise InvalidRequestError("Need about two years of weekly data")
    fit = STL(series.to_numpy(), period=52, robust=True).fit()
    frame = pd.DataFrame({
        "week": (series.index - pd.Timedelta(days=6)).strftime("%Y-%m-%d"),
        "actual": series.to_numpy(), "trend": fit.trend, "seasonal": fit.seasonal,
        "remainder": fit.resid,
    }).round(2)

    def strength(component) -> float:
        denominator = (component + fit.resid).var()
        return max(0.0, 1 - fit.resid.var() / denominator) if denominator else 0.0

    first, last = fit.trend[:8].mean(), fit.trend[-8:].mean()
    return result(
        [f"Seasonal strength {strength(fit.seasonal):.2f}, trend strength "
         f"{strength(fit.trend):.2f} (0 to 1).",
         f"The trend moved {(last / first - 1) * 100:+.1f}% from the start to the end." if first
         else "The trend starts at zero.",
         "Only two years of data: the yearly pattern is estimated from two examples."],
        chart("Actual and trend", "line", frame, "week", ["actual", "trend"]),
        chart("Seasonal part", "line", frame, "week", ["seasonal"]),
        table("Decomposition", frame),
    )
