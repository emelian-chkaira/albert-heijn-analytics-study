from typing import Protocol


class Analyst(Protocol):
    mode: str  # "claude" or "offline"

    def ask(self, question: str, history: list[tuple[str, str]]) -> dict:
        """Return answer, steps (tool names), artifacts and mode."""
        ...
