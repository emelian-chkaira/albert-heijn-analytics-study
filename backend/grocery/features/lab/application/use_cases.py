from grocery.features.lab.application.ports import AnalysisEngine


class RunAnalysis:
    def __init__(self, engine: AnalysisEngine) -> None:
        self._engine = engine

    def specs(self) -> list[dict]:
        return self._engine.specs()

    def execute(self, dataset: str, key: str, inputs: dict) -> dict:
        return self._engine.run(dataset, key, inputs)
