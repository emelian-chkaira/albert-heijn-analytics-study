"""Shapes of the assistant API responses."""

from pydantic import BaseModel


class HitOut(BaseModel):
    source: str
    heading: str
    text: str
    score: float


class SearchOut(BaseModel):
    query: str
    hits: list[HitOut]
