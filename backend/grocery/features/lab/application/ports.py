from typing import Protocol


class AnalysisEngine(Protocol):
    def specs(self) -> list[dict]: ...

    def run(self, dataset: str, key: str, inputs: dict) -> dict: ...
