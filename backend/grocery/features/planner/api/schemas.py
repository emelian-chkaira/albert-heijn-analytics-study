"""Shapes of the planner requests and responses."""

from datetime import date, datetime

from pydantic import BaseModel, Field


class PinIn(BaseModel):
    week_start: date
    product_id: int
    discount: float | None = Field(None, ge=0.15, le=0.25)


class BanIn(BaseModel):
    product_id: int
    week_start: date | None = None


class SettingsIn(BaseModel):
    weeks: int = Field(8, ge=1, le=12)
    size: int = Field(12, ge=1, le=24)
    max_per_category: int = Field(3, ge=1, le=8)
    cooldown_weeks: int = Field(2, ge=0, le=8)
    weight_margin: float = Field(1.0, ge=0, le=1)
    weight_revenue: float = Field(0.4, ge=0, le=1)
    weight_volume: float = Field(0.4, ge=0, le=1)
    weight_stock: float = Field(0.5, ge=0, le=1)
    weight_events: float = Field(0.6, ge=0, le=1)
    max_weekly_loss: float = Field(600.0, ge=0, le=100_000)
    cannibalisation: float = Field(0.15, ge=0, le=0.8)
    pull_forward: float = Field(0.10, ge=0, le=0.8)
    lead_days_fresh: int = Field(3, ge=0, le=60)
    lead_days_other: int = Field(14, ge=0, le=90)
    event_lifts: dict[str, float] = Field(default_factory=dict, max_length=40)
    pins: list[PinIn] = Field(default_factory=list, max_length=200)
    bans: list[BanIn] = Field(default_factory=list, max_length=200)


class AccuracyOut(BaseModel):
    weeks_ahead: int
    wape: float
    naive_wape: float


class EventOut(BaseModel):
    key: str
    name: str
    kind: str
    start: date
    end: date
    lift: float
    tip: str
    products: list[str]


class OptionsOut(BaseModel):
    weeks: list[date]
    today: date
    defaults: SettingsIn
    accuracy: list[AccuracyOut]
    events: list[EventOut]


class LadderOut(BaseModel):
    discount: float
    units: float
    net_margin: float
    extra_revenue: float
    allowed: bool


class EntryOut(BaseModel):
    product_id: int
    name: str
    category: str
    status: str  # picked | pinned | planned | available | blocked
    reason: str
    discount: float
    base_price: float
    offer_price: float
    units: float
    high_units: float
    base_units: float
    extra_units: float
    extra_revenue: float
    gross_margin: float
    net_margin: float
    score: float
    event_lift: float
    events: list[str]
    recent_promo: bool  # promoted in the 30 days before: affects the allowed "was" price
    stockout_share: float
    overstock_share: float
    stock_on_hand: int | None
    order_by: date
    order_late: bool
    ladder: list[LadderOut]


class TotalsOut(BaseModel):
    items: int
    planned: int  # of the items, already on the promotion calendar
    own_margin: float  # net margin of the planner's own picks and pins
    net_margin: float
    gross_margin: float
    extra_revenue: float
    extra_units: float
    avg_discount: float
    categories: int


class WeekEventOut(BaseModel):
    key: str
    name: str
    kind: str


class WeekOut(BaseModel):
    week_start: date
    events: list[WeekEventOut]
    warnings: list[str]
    totals: TotalsOut
    entries: list[EntryOut]


class PlanOut(BaseModel):
    weeks: list[WeekOut]
    totals: TotalsOut


class GroupOut(BaseModel):
    promotions: int
    uplift: float
    margin_effect: float
    revenue_effect: float


class ByDiscountOut(GroupOut):
    discount: float


class ByCategoryOut(GroupOut):
    category: str


class ByMonthOut(GroupOut):
    month: str


class ProductResultOut(BaseModel):
    name: str
    category: str
    promotions: int
    uplift: float
    margin_effect: float


class ReviewOut(BaseModel):
    promotions: int
    paid_off_share: float
    uplift: float
    dip: float
    cannibalisation: float
    margin_effect: float
    revenue_effect: float
    by_discount: list[ByDiscountOut]
    by_category: list[ByCategoryOut]
    by_month: list[ByMonthOut]
    best: list[ProductResultOut]
    worst: list[ProductResultOut]


class PublishedItemOut(BaseModel):
    product_id: int
    discount: float
    offer_price: float


class PublishedFlyerOut(BaseModel):
    week_start: date
    items: list[PublishedItemOut]
    published_at: datetime


class SavePlanIn(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    settings: SettingsIn


class SavedPlanOut(BaseModel):
    id: int
    name: str
    settings: SettingsIn
    totals: TotalsOut
    created_at: datetime
