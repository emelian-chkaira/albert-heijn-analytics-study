"""Shapes of the forecasting requests and responses."""

from datetime import date

from pydantic import BaseModel, ConfigDict, Field


class HistoryPoint(BaseModel):
    week_start: date
    units: int
    revenue: float
    promo: bool


class ForecastPoint(BaseModel):
    week_start: date
    p10: float
    p50: float
    p90: float


class SeriesOut(BaseModel):
    history: list[HistoryPoint]
    forecast: list[ForecastPoint]
    series_count: int


class RiskOut(BaseModel):
    store_id: int
    store: str
    product_id: int
    product: str
    category: str
    stock_on_hand: int
    forecast_4w: float
    weeks_of_cover: float
    status: str


class MetricOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    model: str
    horizon: int
    wape: float
    mae: float
    bias: float


class MetricsOut(BaseModel):
    metrics: list[MetricOut]
    report: dict


class WhatIfIn(BaseModel):
    store_id: int
    product_id: int
    discount: float = Field(ge=0, le=0.5, description="0.2 means 20% off in all four weeks")


class WhatIfPoint(BaseModel):
    week_start: date
    baseline: float
    scenario: float


class WhatIfOut(BaseModel):
    points: list[WhatIfPoint]
    baseline_units: float
    scenario_units: float
    uplift: float
    baseline_revenue: float
    scenario_revenue: float
