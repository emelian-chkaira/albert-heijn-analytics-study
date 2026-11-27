"""Shape of the overview response."""

from datetime import date

from pydantic import BaseModel


class WeekValue(BaseModel):
    week_start: date
    value: float


class OverviewOut(BaseModel):
    last_week: date
    revenue_4w: float
    revenue_prev_4w: float
    units_4w: int
    active_customers_4w: int
    customers: int
    forecast_units_4w: float
    model_wape: float
    naive_wape: float
    stockout_risks: int
    overstocks: int
    offers: int
    segments: int
    weekly_revenue: list[WeekValue]
