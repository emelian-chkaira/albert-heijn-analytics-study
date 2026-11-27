"""Shapes of the flyer responses."""

from datetime import date

from pydantic import BaseModel


class LadderStep(BaseModel):
    discount: float
    units: float
    extra_margin: float | None


class FlyerItemOut(BaseModel):
    rank: int
    product_id: int
    role: str
    product: str
    category: str
    quantity: str
    regular_price: float
    offer_price: float
    discount: float
    base_units: float
    promo_units: float
    extra_units: float
    uplift: float
    extra_revenue: float
    extra_margin: float
    ladder: list[LadderStep]
    reason: str
    best_segment: str | None
    best_segment_share: float


class FlyerSummary(BaseModel):
    items: int
    margin_drivers: int
    traffic_builders: int
    extra_units: float
    extra_revenue: float
    extra_margin: float
    driver_margin: float
    builder_margin_cost: float
    avg_discount: float
    branch_order_units: int


class ExcludedOut(BaseModel):
    product: str
    reason: str


class PlannedPromoOut(BaseModel):
    """A promotion that was already planned for the flyer week (not chosen by the model)."""

    product_id: int
    product: str
    category: str
    quantity: str
    regular_price: float
    offer_price: float
    discount: float


class FlyerOut(BaseModel):
    week_start: date
    summary: FlyerSummary
    items: list[FlyerItemOut]
    excluded: list[ExcludedOut]
    planned: list[PlannedPromoOut]


class BranchOrderOut(BaseModel):
    store_id: int
    store: str
    product_id: int
    product: str
    base_units: float
    promo_units: float
    high_units: float
    stock_on_hand: int
    order_units: int
