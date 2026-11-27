"""Shapes of the catalog responses (Pydantic). Mirrored in the frontend types."""

from datetime import date

from pydantic import BaseModel, ConfigDict


class StoreOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)  # can be built from a database row

    id: int
    name: str
    city: str
    street: str
    postcode: str
    lat: float
    lon: float
    catchment: str


class ProductOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    barcode: str
    name: str
    brand: str
    quantity: str
    category: str
    tier: str
    base_price: float
    price_source: str
    nutriscore: str


class MetaOut(BaseModel):
    stores: list[StoreOut]
    products: list[ProductOut]
    categories: list[str]
    first_week: date
    last_week: date
    customers: int
    transaction_lines: int
    real_prices: int
