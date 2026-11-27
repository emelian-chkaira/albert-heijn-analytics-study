"""Use cases of the flyer planner."""

from dataclasses import replace
from datetime import date, timedelta

import pandas as pd

from grocery.features.planner.application.ports import FlyerBoard, ModelFactory, PlannerData
from grocery.features.planner.domain import planning, review
from grocery.features.planner.domain.events import events_between
from grocery.shared.errors import InvalidRequestError

TRAIN_HORIZONS = (1, 2, 3, 4, 6, 8, 10, 12)
PLAN_WEEKS = 12
DISCOUNTS = (0.0, 0.15, 0.20, 0.25)  # the model has only seen these depths


class BuildPlanningDemand:
    """Batch step: units per week, product and discount for the next 12 weeks (all branches)."""

    def __init__(self, new_model: ModelFactory) -> None:
        self._new_model = new_model

    def execute(self, features: pd.DataFrame) -> pd.DataFrame:
        known = features[features["y"].notna() & features["horizon"].isin(TRAIN_HORIZONS)]
        model = self._new_model().fit(known)
        ahead = features[features["origin_week"] == features["origin_week"].max()]
        ahead = ahead.reset_index(drop=True)
        frames = []
        for discount in DISCOUNTS:
            predicted = model.predict(ahead.assign(promo_target=discount))
            frames.append(
                ahead[["target_week", "product_id"]]
                .assign(discount=discount, units=predicted["p50"], high_units=predicted["p90"])
                .groupby(["target_week", "product_id", "discount"], as_index=False)[
                    ["units", "high_units"]
                ]
                .sum()
            )
        return pd.concat(frames, ignore_index=True).rename(columns={"target_week": "week_start"})


def _weeks(demand: pd.DataFrame) -> list[date]:
    return sorted(demand["week_start"].unique())


class PlanFlyers:
    def __init__(self, data: PlannerData) -> None:
        self._data = data

    def options(self) -> dict:
        inputs = self._data.inputs()
        weeks = _weeks(inputs.demand)
        first = weeks[0]
        calendar = events_between(first, first + timedelta(days=365))
        names = inputs.products[["name", "category"]]
        return {
            "weeks": weeks,
            "today": first - timedelta(days=1),
            "defaults": planning.Settings(),
            "accuracy": inputs.accuracy,
            "events": [
                {
                    "key": e.key, "name": e.name, "kind": e.kind, "start": e.start, "end": e.end,
                    "lift": e.lift, "tip": e.tip,
                    "products": [n for n, c in names.itertuples(index=False) if e.covers(n, c)],
                }
                for e in calendar
            ],
        }

    def plan(self, settings: planning.Settings) -> dict:
        inputs = self._data.inputs()
        available = _weeks(inputs.demand)
        if not 1 <= settings.weeks <= len(available):
            raise InvalidRequestError(f"Choose between 1 and {len(available)} weeks")
        weeks = available[: settings.weeks]
        events = events_between(weeks[0], weeks[-1] + timedelta(days=6))
        rows = planning.candidates(inputs.demand, inputs.products, weeks, events, settings)
        rows = planning.score(rows, planning.stock_summary(inputs.risks), weeks, settings)
        drafted = planning.draft(rows, weeks, inputs.promotions, settings)

        ladders: dict = {}
        for row in rows.sort_values("discount").to_dict("records"):
            ladders.setdefault((row["week_start"], row["product_id"]), []).append(
                {k: row[k] for k in ("discount", "units", "net_margin", "extra_revenue", "allowed")}
            )
        today = available[0] - timedelta(days=1)
        out = []
        for index, week in enumerate(drafted):
            start = week["week_start"]
            entries = []
            for e in week["entries"]:
                due = planning.order_by(start, e["category"], settings)
                entries.append(
                    {
                        **{k: e[k] for k in (
                            "product_id", "name", "category", "status", "reason", "discount",
                            "base_price", "offer_price", "units", "high_units", "base_units",
                            "extra_units", "extra_revenue", "gross_margin", "net_margin", "score",
                            "event_lift", "events", "recent_promo", "stockout_share",
                            "overstock_share",
                        )},
                        # Today's stock only tells something about the first week.
                        "stock_on_hand": int(e["stock_on_hand"]) if index == 0 else None,
                        "order_by": due,
                        "order_late": due <= today,
                        "ladder": ladders[(start, e["product_id"])],
                    }
                )  # fmt: skip
            inside = [e for e in entries if e["status"] in ("picked", "pinned", "planned")]
            entries.sort(key=lambda e: -e["score"])
            out.append(
                {
                    "week_start": start,
                    "events": [
                        {"key": ev.key, "name": ev.name, "kind": ev.kind}
                        for ev in events
                        if ev.start <= start + timedelta(days=6) and ev.end >= start
                    ],
                    "warnings": week["warnings"],
                    "totals": _totals(inside),
                    "entries": entries,
                }
            )  # fmt: skip
        every = [
            e for w in out for e in w["entries"] if e["status"] in ("picked", "pinned", "planned")
        ]
        return {"weeks": out, "totals": _totals(every)}


def _totals(items: list[dict]) -> dict:
    return {
        "items": len(items),
        "planned": sum(e["status"] == "planned" for e in items),
        "own_margin": float(sum(e["net_margin"] for e in items if e["status"] != "planned")),
        "net_margin": float(sum(e["net_margin"] for e in items)),
        "gross_margin": float(sum(e["gross_margin"] for e in items)),
        "extra_revenue": float(sum(e["extra_revenue"] for e in items)),
        "extra_units": float(sum(e["extra_units"] for e in items)),
        "avg_discount": float(sum(e["discount"] for e in items) / len(items)) if items else 0.0,
        "categories": len({e["category"] for e in items}),
    }


class ReviewPromotions:
    def __init__(self, data: PlannerData) -> None:
        self._data = data

    def execute(self) -> dict:
        sales, products = self._data.weekly_sales()
        return review.review(review.past_promotions(sales, products))


class PublishFlyer:
    """Put the draft of the next week in front of shoppers."""

    def __init__(self, flyers: PlanFlyers, board: FlyerBoard) -> None:
        self._flyers, self._board = flyers, board

    def current(self) -> dict | None:
        return self._board.get(self._board.next_week())

    def execute(self, settings: planning.Settings) -> dict:
        # Recalculated here: prices never come from the browser.
        week = self._board.next_week()
        first = self._flyers.plan(replace(settings, weeks=1))["weeks"][0]
        items = [
            {k: e[k] for k in ("product_id", "discount", "offer_price")}
            for e in first["entries"]
            if e["status"] in ("picked", "pinned", "planned")
        ]
        if not items:
            raise InvalidRequestError("This draft has no offers to publish")
        return self._board.put(week, items)

    def withdraw(self) -> None:
        self._board.remove(self._board.next_week())
