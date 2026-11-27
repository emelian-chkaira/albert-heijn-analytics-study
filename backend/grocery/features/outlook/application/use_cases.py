"""Use cases: forecast a measure, and review quarterly performance."""

from collections.abc import Mapping

from grocery.features.outlook.application.ports import SalesHistory
from grocery.features.outlook.domain.backtest import Model
from grocery.features.outlook.domain.engine import forecast
from grocery.features.outlook.domain.quarters import project_quarters, quarterly_table
from grocery.shared.errors import InvalidRequestError

PROJECTION_WEEKS = 22  # reaches the end of the quarter after the current one


class ForecastMeasure:
    def __init__(self, history: SalesHistory, models: Mapping[str, Model]) -> None:
        self._history = history
        self._models = models

    def execute(
        self,
        metric: str = "revenue",
        grain: str = "week",
        horizon: int | None = None,
        category: str | None = None,
        branch: str | None = None,
    ) -> dict:
        info = self._history.describe(metric)
        if not info["additive"]:
            raise InvalidRequestError(f"{info['label']} is a ratio; forecast an amount instead")
        daily = self._history.daily(metric, {"category": category, "branch": branch})
        return {
            "metric": metric, **info,
            "filters": {"category": category, "branch": branch},
            **forecast(daily, grain, horizon, self._models),
        }


class ReviewQuarters:
    def __init__(self, history: SalesHistory, models: Mapping[str, Model]) -> None:
        self._history = history
        self._models = models

    def execute(self, metric: str = "revenue", split: str | None = None,
                outlook: bool = True) -> dict:
        info = self._history.describe(metric)
        first, last = self._history.span()
        values = self._history.quarterly(metric, None)
        rows = quarterly_table(values, first, last)

        groups = []
        if split:
            parts = self._history.quarterly(metric, split)
            for name, part in parts.groupby("group"):
                groups.append({"group": str(name),
                               "quarters": quarterly_table(part, first, last)})
            complete = [r["quarter"] for r in rows if r["complete"]]
            if complete:
                latest = complete[-1]
                groups.sort(key=lambda g: -next(
                    (q["value"] for q in g["quarters"] if q["quarter"] == latest), 0))

        projection, method, note = [], None, None
        if outlook and info["additive"]:
            daily = self._history.daily(metric, {})
            try:
                result = forecast(daily, "week", PROJECTION_WEEKS, self._models)
            except InvalidRequestError as exc:
                note = f"No projection: {exc}"
            else:
                projection = project_quarters(daily, result["forecast"])
                method = {"model": result["model"], "wape_pct": result["accuracy"]["wape_pct"]}
        elif outlook:
            note = "Ratios are not projected."
        return {
            "metric": metric, **info, "split": split,
            "data_from": str(first.date()), "data_to": str(last.date()),
            "quarters": rows, "groups": groups,
            "projection": projection, "projection_method": method, "note": note,
        }
