"""Port of the branches feature (read-only)."""

from typing import Protocol


class BranchQueries(Protocol):
    def branches(self) -> list[dict]: ...
    def detail(self, store_id: int) -> dict: ...
