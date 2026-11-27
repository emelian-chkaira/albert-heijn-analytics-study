"""The analyst's tools: each is an input model plus a handler.

The schema sent to the model and the input validation both come from the pydantic
class. Every analysis in the lab becomes a tool automatically.
"""

import json
from collections.abc import Callable
from dataclasses import dataclass
from typing import Literal

import pandas as pd
from pydantic import BaseModel, ConfigDict, Field, ValidationError, create_model

from grocery.features.kpis.infrastructure.monthly import monthly
from grocery.features.lab.domain.registry import ANALYSES, Analysis
from grocery.features.lab.infrastructure.engine import SuiteEngine
from grocery.features.outlook.application.use_cases import ForecastMeasure, ReviewQuarters
from grocery.features.outlook.infrastructure.history import WarehouseSalesHistory
from grocery.features.outlook.infrastructure.models import MODELS
from grocery.features.warehouse.infrastructure import metrics
from grocery.features.warehouse.infrastructure.store import DatasetStore
from grocery.shared.artifacts import chart, records, table
from grocery.shared.errors import InvalidRequestError, NotFoundError

Measure = Literal["revenue", "margin", "units", "baskets", "margin_pct", "basket_value",
                  "active_customers", "promo_share"]
Dimension = Literal["category", "branch", "city", "catchment", "tier", "brand", "product"]


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid")


class NoInput(Input):
    pass


class SqlInput(Input):
    query: str = Field(description="One DuckDB SELECT over sales_lines, baskets, "
                                   "weekly_product or customers")
    title: str


class ChartInput(SqlInput):
    chart_type: Literal["bar", "line", "scatter"]
    x: str
    y: str


class ChangeInput(Input):
    measure: Measure = "revenue"
    split: Dimension = "category"
    period: Literal["month", "quarter"] = "month"


class ForecastInput(Input):
    measure: Literal["revenue", "margin", "units", "baskets"] = "revenue"
    grain: Literal["day", "week", "month"] = "week"
    horizon: int | None = Field(None, ge=1, le=60)
    category: str | None = None
    branch: str | None = None


class QuarterInput(Input):
    measure: Measure = "revenue"
    split: Literal["category", "branch", "catchment", "tier"] | None = None


@dataclass(frozen=True)
class Tool:
    name: str
    description: str
    input_model: type[BaseModel]
    handler: Callable[[BaseModel], tuple[object, list[dict]]]


def _field(param) -> tuple:
    kind = {"number": float, "columns": list[str]}.get(param.type, str)
    if not param.required:
        return (kind | None, Field(None, description=param.label))
    return (kind | None, Field(None, description=f"{param.label} (omit for the usual choice)"))


class Toolbox:
    def __init__(self, store: DatasetStore) -> None:
        self._store = store
        self._engine = SuiteEngine(store)
        self._history = WarehouseSalesHistory(store)
        self._tools: dict[str, Tool] = {}
        self._register("describe_data", "Datasets, their columns and the date range.", NoInput,
                       self._describe)
        self._register("run_sql", "Read-only SQL for totals, filters and rankings.", SqlInput,
                       self._sql)
        self._register("create_chart", "Run SQL and show it as a chart.", ChartInput, self._chart)
        self._register("explain_change",
                       "What drove the change between the last two complete periods.",
                       ChangeInput, self._explain)
        self._register("forecast_measure",
                       "Forecast a measure with eight backtested models and ranges.",
                       ForecastInput, self._forecast)
        self._register("quarterly_review",
                       "Quarterly values, growth rates and the expected current and next quarter.",
                       QuarterInput, self._quarters)
        self._register("kpi_status", "Recent monthly values of the main measures.", NoInput,
                       self._kpis)
        for entry in ANALYSES.values():
            self._register_analysis(entry)

    def _register(self, name, description, model, handler) -> None:
        self._tools[name] = Tool(name, description, model, handler)

    def _register_analysis(self, entry: Analysis) -> None:
        fields = {p.name: _field(p) for p in entry.params}
        model = create_model(f"{entry.key}_input", __base__=Input, **fields)

        def handler(args: BaseModel):
            given = {k: v for k, v in args.model_dump().items() if v is not None}
            outcome = self._engine.run(entry.dataset, entry.key, {**entry.example, **given})
            data = {
                "summary": outcome["summary"],
                "tables": [{"title": a["title"], "rows": a["rows"][:30]}
                           for a in outcome["artifacts"] if a["type"] == "table"],
            }
            return data, outcome["artifacts"]

        self._register(entry.key, f"{entry.description} (dataset {entry.dataset})", model, handler)

    # --- handlers -------------------------------------------------------------
    def context(self) -> str:
        with self._store.open("sales_lines") as db:
            span = db.fetch("SELECT min(date) AS lo, max(date) AS hi FROM data").iloc[0]
        lines = [f"Sales from {str(span['lo'])[:10]} to {str(span['hi'])[:10]}."]
        for key in self._store.builtin_files():
            with self._store.open(key) as db:
                columns = ", ".join(f"{n} ({k})" for n, k in db.schema.items())
            lines.append(f"- {key}: {columns}")
        return "\n".join(lines)

    def _describe(self, _: NoInput):
        return {"datasets": self.context()}, []

    def _sql(self, args: SqlInput):
        with self._store.open("sales_lines", timeout_s=30, max_rows=100) as db:
            frame = db.query(args.query)
        return records(frame), [table(args.title, frame)]

    def _chart(self, args: ChartInput):
        with self._store.open("sales_lines", timeout_s=30, max_rows=100) as db:
            frame = db.query(args.query)
        if args.x not in frame or args.y not in frame:
            raise InvalidRequestError(f"x and y must be result columns: {list(frame.columns)}")
        return records(frame), [chart(args.title, args.chart_type, frame, args.x, [args.y])]

    def _explain(self, args: ChangeInput):
        measure = metrics.metric(args.measure)
        unit = args.period
        with self._store.open("sales_lines") as db:
            last = pd.Timestamp(db.fetch("SELECT max(date) AS m FROM data")["m"][0])
            alias = "M" if unit == "month" else "Q"
            current = last.to_period(alias)
            if last.normalize() < current.end_time.normalize():
                current -= 1
            previous = current - 1
            bounds = [previous.start_time, current.start_time]
            bucket = f"date_trunc('{unit}', date)"
            totals = db.fetch(
                f"SELECT {bucket} AS p, ({measure.sql})::DOUBLE AS v FROM data "
                f"WHERE {bucket} IN (?, ?) GROUP BY 1",
                bounds,
            )
            parts = db.fetch(
                f"SELECT CAST({args.split} AS VARCHAR) AS segment, {bucket} AS p, "
                f"({measure.sql})::DOUBLE AS v FROM data WHERE {bucket} IN (?, ?) GROUP BY 1, 2",
                bounds,
            )
        values = {pd.Timestamp(r.p): r.v for r in totals.itertuples()}
        before, after = values.get(bounds[0]), values.get(bounds[1])
        if before is None or after is None:
            raise InvalidRequestError("Need two complete periods to compare")
        wide = parts.pivot(index="segment", columns="p", values="v").fillna(0)
        wide.columns = [pd.Timestamp(c) for c in wide.columns]
        drivers = pd.DataFrame({
            args.split: wide.index, "previous": wide[bounds[0]].round(2).to_numpy(),
            "current": wide[bounds[1]].round(2).to_numpy(),
        })
        drivers["change"] = (drivers["current"] - drivers["previous"]).round(2)
        drivers = drivers.sort_values("change", key=abs, ascending=False).head(10)
        data = {
            "measure": measure.label, "previous_period": str(previous),
            "current_period": str(current), "previous": before, "current": after,
            "change_pct": round((after / before - 1) * 100, 2) if before else None,
            "split": args.split, "drivers": records(drivers),
        }
        title = f"{measure.label}: {previous} to {current}"
        return data, [chart(title, "bar", drivers, args.split, ["change"]), table(title, drivers)]

    def _forecast(self, args: ForecastInput):
        outcome = ForecastMeasure(self._history, MODELS).execute(
            args.measure, args.grain, args.horizon, args.category, args.branch
        )
        history = pd.DataFrame(outcome["history"]).tail(52).rename(columns={"value": "actual"})
        future = pd.DataFrame(outcome["forecast"]).rename(columns={"value": "forecast"})
        joined = pd.concat([history, future], ignore_index=True)
        title = f"Forecast of {outcome['label'].lower()} per {args.grain}"
        artifacts = [
            chart(title, "line", joined, "period", ["actual", "forecast"],
                  band=("low_80", "high_80")),
            table("Forecast", future.round(1)),
            table("Model backtest", pd.DataFrame(outcome["leaderboard"]).round(3)),
        ]
        keys = ("label", "model", "accuracy", "skill_vs_naive_pct", "total", "notes", "forecast")
        return {k: outcome[k] for k in keys}, artifacts

    def _quarters(self, args: QuarterInput):
        outcome = ReviewQuarters(self._history, MODELS).execute(args.measure, args.split)
        rows = pd.DataFrame(outcome["quarters"])
        artifacts = [
            chart(f"Quarterly {outcome['label'].lower()}", "bar", rows, "quarter", ["value"]),
            table("Quarters", rows),
        ]
        if outcome["projection"]:
            artifacts.append(table("Projection", pd.DataFrame(outcome["projection"])))
        keys = ("label", "quarters", "projection", "note", "groups")
        return {k: outcome[k] for k in keys}, artifacts

    def _kpis(self, _: NoInput):
        frames = []
        for key in ("revenue", "margin_pct", "basket_value", "active_customers", "promo_share"):
            values = monthly(self._store, key).tail(3)
            frames.append(values.assign(measure=metrics.metric(key).label))
        wide = pd.concat(frames).pivot(index="measure", columns="month", values="value")
        wide = wide.round(2).reset_index()
        return records(wide), [table("Last three complete months", wide)]

    # --- the interface the agent loop uses -----------------------------------
    def schemas(self) -> list[dict]:
        return [
            {"name": t.name, "description": t.description,
             "input_schema": t.input_model.model_json_schema()}
            for t in self._tools.values()
        ]

    def execute(self, name: str, raw_input: dict) -> tuple[str, bool, list[dict]]:
        """Run a tool; failures go back to the model so it can correct itself."""
        selected = self._tools.get(name)
        if selected is None:
            return f"Unknown tool '{name}'", True, []
        try:
            data, artifacts = selected.handler(selected.input_model.model_validate(raw_input))
        except ValidationError as exc:
            return f"Invalid input: {exc.errors(include_url=False)}"[:1000], True, []
        except (InvalidRequestError, NotFoundError) as exc:
            return str(exc), True, []
        return json.dumps(data, default=str)[:30_000], False, artifacts
