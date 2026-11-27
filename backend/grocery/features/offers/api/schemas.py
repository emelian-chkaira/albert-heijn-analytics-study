"""Shapes of the offers responses."""

from pydantic import BaseModel


class OfferSummary(BaseModel):
    evaluation: dict
    by_type: list[dict]
    top_products: list[dict]
    customers_with_offers: int
