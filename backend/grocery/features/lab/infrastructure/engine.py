"""Adapter: run a registered analysis against one dataset."""

from grocery.features.lab.domain.registry import ANALYSES, parse
from grocery.features.lab.infrastructure import suite  # noqa: F401  (registers the analyses)
from grocery.features.warehouse.infrastructure.store import DatasetStore
from grocery.shared.errors import InvalidRequestError, NotFoundError


class SuiteEngine:
    def __init__(self, store: DatasetStore) -> None:
        self._store = store

    def specs(self) -> list[dict]:
        return [a.spec() for a in ANALYSES.values()]

    def run(self, dataset: str, key: str, inputs: dict) -> dict:
        selected = ANALYSES.get(key)
        if selected is None:
            raise NotFoundError("Unknown analysis")
        kwargs = {p.name: parse(p, inputs.get(p.name, p.default)) for p in selected.params}
        with self._store.open(dataset) as db:
            try:
                return selected.run(db, **kwargs)
            except (ValueError, KeyError, ZeroDivisionError, FloatingPointError) as exc:
                raise InvalidRequestError(
                    f"This analysis does not work with those columns ({type(exc).__name__})"
                ) from exc
