"""Shapes of the segmentation responses."""

from pydantic import BaseModel


class SegmentOut(BaseModel):
    id: int
    name: str
    description: str
    size: int
    share: float
    profile: dict
    offer_mix: dict[str, int]
    top_offered_products: list[str]


class ScatterPoint(BaseModel):
    customer_id: int
    segment_id: int
    x: float
    y: float
