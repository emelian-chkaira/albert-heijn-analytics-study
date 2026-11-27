"""Request and response shapes of the experiment planner."""

from pydantic import BaseModel, Field


class ProductShareOut(BaseModel):
    product_id: int
    name: str
    category: str
    share: float  # of active shoppers who buy it in an average week


class BaselinesOut(BaseModel):
    weekly_shoppers: int
    weeks: int
    products: list[ProductShareOut]


class SizeIn(BaseModel):
    baseline: float = Field(0.1, ge=0.002, le=0.95, description="share buying without the offer")
    lift: float = Field(0.2, ge=-0.9, le=5, description="relative change to detect, 0.2 = +20%")
    alpha: float = Field(0.05, ge=0.001, le=0.2, description="accepted false-alarm rate")
    power: float = Field(0.8, ge=0.5, le=0.99, description="chance to find a real effect")


class CurvePointOut(BaseModel):
    per_group: int
    power: float


class SizeOut(BaseModel):
    per_group: int
    total: int
    rate_a: float
    rate_b: float
    curve: list[CurvePointOut]


class SimulateIn(BaseModel):
    baseline: float = Field(0.1, ge=0.002, le=0.95)
    lift: float = Field(0.0, ge=-0.9, le=5, description="the TRUE effect; 0 = no effect")
    alpha: float = Field(0.05, ge=0.001, le=0.2)
    per_group: int = Field(1000, ge=20, le=500_000)
    runs: int = Field(2000, ge=100, le=5000)
    looks: int = Field(1, ge=1, le=20, description="how often the result is checked")
    seed: int = Field(1, ge=0, le=2**31)


class ExampleOut(BaseModel):
    rate_a: float
    rate_b: float
    difference: float
    low: float
    high: float
    p_value: float
    significant: bool


class BarOut(BaseModel):
    difference: float
    significant: int
    not_significant: int


class SimulationOut(BaseModel):
    example: ExampleOut
    true_difference: float
    significant_share: float
    peeking_share: float
    looks: int
    histogram: list[BarOut]
