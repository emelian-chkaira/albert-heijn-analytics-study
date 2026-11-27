"""Adapter: the analyst built from a planner, the tools and the agent loop."""

from grocery.features.analyst.domain.conversation import SYSTEM
from grocery.features.analyst.infrastructure.claude import ClaudePlanner
from grocery.features.analyst.infrastructure.graph import run_agent
from grocery.features.analyst.infrastructure.offline import OfflinePlanner
from grocery.features.analyst.infrastructure.tools import Toolbox
from grocery.features.warehouse.infrastructure.store import DatasetStore


class AgentAnalyst:
    def __init__(self, store: DatasetStore, api_key: str | None, model: str, effort: str) -> None:
        self._store = store
        self.mode = "claude" if api_key else "offline"
        self._planner = (
            ClaudePlanner(api_key, model, effort) if api_key else OfflinePlanner()
        )

    def ask(self, question: str, history: list[tuple[str, str]]) -> dict:
        toolbox = Toolbox(self._store)
        system = SYSTEM.format(context=toolbox.context())
        return {**run_agent(self._planner, toolbox, system, question, history), "mode": self.mode}
