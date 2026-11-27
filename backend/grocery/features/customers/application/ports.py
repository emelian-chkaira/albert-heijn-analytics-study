"""Port of the customers feature (read-only: a 360-degree view of one customer)."""

from typing import Protocol


class CustomerQueries(Protocol):
    def page(self, segment_id: int | None, store_id: int | None, lapsing: bool,
             limit: int, offset: int) -> dict: ...  # fmt: skip
    def detail(self, customer_id: int) -> dict: ...
