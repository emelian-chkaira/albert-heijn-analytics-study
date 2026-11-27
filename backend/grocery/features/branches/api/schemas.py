"""Shapes of the branches responses."""

from datetime import date

from pydantic import BaseModel


class BranchRow(BaseModel):
    id: int
    name: str
    city: str
    catchment: str
    lat: float
    lon: float
    customers: int
    revenue_4w: float
    growth: float  # last 4 weeks against the 4 before
    avg_basket: float
    promo_share: float
    revenue_per_customer: float
    spend_index: int  # 100 = network average
    forecast_revenue_4w: float
    stockout_risks: int
    overstocks: int
    top_segment: str


class WeekValue(BaseModel):
    week_start: date
    value: float


class MixRow(BaseModel):
    name: str
    share: float
    network_share: float
    index: int


class BranchProduct(BaseModel):
    product: str
    category: str
    units: int
    revenue: float


class BranchRisk(BaseModel):
    product: str
    status: str
    stock_on_hand: int
    forecast_4w: float
    weeks_of_cover: float


class FlyerPrep(BaseModel):
    product: str
    base_units: float
    promo_units: float
    stock_on_hand: int
    order_units: int


class BranchDetail(BaseModel):
    branch: BranchRow
    weekly_revenue: list[WeekValue]
    categories: list[MixRow]
    segments: list[MixRow]
    top_products: list[BranchProduct]
    risks: list[BranchRisk]
    flyer_prep: list[FlyerPrep]
    insights: list[str]
