"""Shapes of the customers responses."""

from datetime import date

from pydantic import BaseModel


class WeekValue(BaseModel):
    week_start: date
    value: float


class CustomerRowOut(BaseModel):
    id: int
    segment_id: int
    segment: str
    home_store: str
    weekly_spend: float
    visits_per_week: float
    recency_weeks: int


class CustomerList(BaseModel):
    total: int
    items: list[CustomerRowOut]


class OfferOut(BaseModel):
    rank: int
    product_id: int
    product: str
    brand: str
    quantity: str
    category: str
    offer_type: str
    discount: float
    base_price: float
    offer_price: float
    score: float
    reason: str


class FlyerPick(BaseModel):
    rank: int
    product: str
    category: str
    regular_price: float
    offer_price: float
    discount: float
    match: float


class TopProduct(BaseModel):
    product: str
    category: str
    weeks_bought: int
    units: int


class CustomerDetail(BaseModel):
    id: int
    segment_id: int
    segment: str
    home_store: str
    visits_per_week: float
    avg_basket_value: float
    avg_items: float
    weekly_spend: float
    promo_share: float
    premium_share: float
    weekend_share: float
    recency_weeks: int
    category_shares: dict[str, float]
    weekly_spend_series: list[WeekValue]
    top_products: list[TopProduct]
    offers: list[OfferOut]
    flyer: list[FlyerPick]
