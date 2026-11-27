"""Port of the dataset feature (read-only)."""

from typing import Protocol


class DatasetQueries(Protocol):
    def tables(self) -> list[dict]: ...
    def rows(self, table: str, page: int, size: int) -> dict: ...
