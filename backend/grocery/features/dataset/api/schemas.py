"""Shapes of the dataset API responses."""

from typing import Any

from pydantic import BaseModel


class ColumnOut(BaseModel):
    name: str
    type: str
    key: bool


class TableOut(BaseModel):
    name: str
    feature: str
    origin: str
    one_row_is: str
    note: str
    rows: int
    columns: list[ColumnOut]


class RowsOut(BaseModel):
    table: str
    page: int
    size: int
    total: int
    columns: list[ColumnOut]
    rows: list[list[Any]]
