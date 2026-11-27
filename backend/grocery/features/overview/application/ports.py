"""Port of the overview feature (read-only: the headline numbers)."""

from typing import Protocol


class OverviewQueries(Protocol):
    def overview(self) -> dict: ...
