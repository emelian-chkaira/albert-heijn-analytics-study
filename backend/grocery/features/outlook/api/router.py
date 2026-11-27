"""HTTP endpoints: business forecasts and quarterly performance."""

from fastapi import APIRouter, Depends, Query

from grocery.features.outlook.application.ports import SalesHistory
from grocery.features.outlook.application.use_cases import ForecastMeasure, ReviewQuarters

router = APIRouter(prefix="/api/outlook", tags=["outlook"])


def history() -> SalesHistory:
    """Placeholder. The real implementation is plugged in by grocery/api/app.py."""
    raise NotImplementedError


def forecast_measure() -> ForecastMeasure:
    raise NotImplementedError


def review_quarters() -> ReviewQuarters:
    raise NotImplementedError


@router.get("/options")
def options(source: SalesHistory = Depends(history)):
    return source.options()


@router.get("/forecast")
def forecast(
    metric: str = "revenue",
    grain: str = Query("week", pattern="^(day|week|month)$"),
    horizon: int | None = Query(None, ge=1, le=60),
    category: str | None = None,
    branch: str | None = None,
    use_case: ForecastMeasure = Depends(forecast_measure),
):
    """Eight models compared by rolling backtest; the best one forecasts, with ranges."""
    return use_case.execute(metric, grain, horizon, category, branch)


@router.get("/quarters")
def quarters(
    metric: str = "revenue",
    split: str | None = Query(None, pattern="^(category|branch|catchment|tier|city|brand)$"),
    use_case: ReviewQuarters = Depends(review_quarters),
):
    """Quarter-on-quarter and year-on-year growth, plus the expected current and next quarter."""
    return use_case.execute(metric, split)
