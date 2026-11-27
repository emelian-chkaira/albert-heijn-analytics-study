"""HTTP endpoints of the forecasting feature."""

from fastapi import APIRouter, Depends, Query

from grocery.features.forecasting.api import schemas as s
from grocery.features.forecasting.application.ports import ForecastQueries
from grocery.features.forecasting.application.use_cases import SimulatePromotion

router = APIRouter(prefix="/api/forecast", tags=["forecast"])


def queries() -> ForecastQueries:
    """Placeholder. The real implementation is plugged in by grocery/api/app.py."""
    raise NotImplementedError


def simulate_promotion() -> SimulatePromotion:
    """Placeholder, see above."""
    raise NotImplementedError


@router.get("/series", response_model=s.SeriesOut)
def series(
    store_id: int | None = None,
    product_id: int | None = None,
    category: str | None = None,
    weeks: int = Query(52, ge=8, le=156),
    q: ForecastQueries = Depends(queries),
):
    """History plus forecast, summed over every series that matches the filters."""
    return q.series(store_id, product_id, category, weeks)


@router.get("/risks", response_model=list[s.RiskOut])
def risks(
    store_id: int | None = None,
    status: str | None = Query(None, pattern="^(stockout_risk|ok|overstock)$"),
    q: ForecastQueries = Depends(queries),
):
    """Stock against forecast, most urgent first."""
    return q.risks(store_id, status)


@router.get("/metrics", response_model=s.MetricsOut)
def metrics(q: ForecastQueries = Depends(queries)):
    """Backtest results of the model and the baselines."""
    return q.metrics()


@router.post("/what-if", response_model=s.WhatIfOut)
def what_if(body: s.WhatIfIn, use_case: SimulatePromotion = Depends(simulate_promotion)):
    """Demand if this product is on promotion for the next four weeks."""
    return use_case.execute(body.store_id, body.product_id, body.discount)
