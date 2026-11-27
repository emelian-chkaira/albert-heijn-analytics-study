"""Draft the next flyers, one week after another.

For every week, product and discount the demand model has predicted units. This
module turns them into money, adjusts for year events and for sales that only move
(from other products or from later weeks), scores each option against the
planner's priorities and fills each flyer while keeping the rules:

  * a product is not promoted again within the cooldown, counting past, already
    planned and drafted promotions;
  * at most N items per category;
  * the flyer's net extra margin may not fall below the weekly loss limit;
  * products likely to run out are kept out of the first two weeks;
  * the planner's pinned items always stay, with a warning when they break a rule.

Pure pandas, so every number can be checked in a test.
"""

from collections import Counter
from dataclasses import dataclass, field
from datetime import date, timedelta

import numpy as np
import pandas as pd

from grocery.features.planner.domain.events import Event

MIN_MARGIN = 1.05  # promotional price must be at least cost x 1.05
STOCKOUT_LIMIT = 0.5
STOCK_MATTERS_WEEKS = 4
# Dutch price rule (ACM): a crossed-out "was" price must be the lowest price of the 30 days before.
# A promotion week that started this many days earlier or less still falls inside that window.
PRICE_MEMORY_DAYS = 36  # today's stock says less and less about later weeks
FRESH = ("Produce", "Meat & fish", "Bakery", "Dairy & eggs", "Ready meals")


@dataclass(frozen=True)
class Pin:
    week_start: date
    product_id: int
    discount: float | None = None


@dataclass(frozen=True)
class Ban:
    product_id: int
    week_start: date | None = None  # None: never


@dataclass(frozen=True)
class Settings:
    weeks: int = 8
    size: int = 12
    max_per_category: int = 3
    cooldown_weeks: int = 2
    weight_margin: float = 1.0
    weight_revenue: float = 0.4
    weight_volume: float = 0.4
    weight_stock: float = 0.5
    weight_events: float = 0.6
    max_weekly_loss: float = 600.0  # the promotion budget: net margin given up per week
    cannibalisation: float = 0.15  # share of extra units taken from the same category
    pull_forward: float = 0.10  # share of extra units borrowed from later weeks
    lead_days_fresh: int = 3
    lead_days_other: int = 14
    event_lifts: dict[str, float] = field(default_factory=dict)  # overrides
    pins: tuple[Pin, ...] = ()
    bans: tuple[Ban, ...] = ()


def lift_of(event: Event, settings: Settings) -> float:
    return settings.event_lifts.get(event.key, event.lift)


def candidates(
    demand: pd.DataFrame,  # week_start, product_id, discount, units, high_units
    products: pd.DataFrame,  # id, name, category, base_price, unit_cost
    weeks: list[date],
    events: list[Event],
    settings: Settings,
) -> pd.DataFrame:
    """One row per week, product and discount, with the money it would make or cost."""
    base = demand[demand["discount"] == 0].rename(
        columns={"units": "base_units", "high_units": "base_high"}
    )[["week_start", "product_id", "base_units", "base_high"]]
    rows = demand[(demand["discount"] > 0) & demand["week_start"].isin(weeks)].merge(
        base, on=["week_start", "product_id"]
    )
    info = products.rename(columns={"id": "product_id"})
    info["unit_margin"] = info["base_price"] - info["unit_cost"]
    by_category = info.groupby("category")[["unit_margin", "base_price"]]
    totals, counts = by_category.transform("sum"), by_category.transform("count")
    # What a unit taken from another product of the same category was worth.
    others = (totals - info[["unit_margin", "base_price"]]) / (counts - 1).clip(lower=1)
    info["other_margin"], info["other_price"] = others["unit_margin"], others["base_price"]
    rows = rows.merge(info, on="product_id")

    # The strongest event that concerns the product that week (lifts do not stack).
    active = {w: [e for e in events if e.start <= w + timedelta(days=6) and e.end >= w]
              for w in weeks}
    lifts, names = [], []
    for week, name, category in zip(rows["week_start"], rows["name"], rows["category"],
                                    strict=True):
        relevant = [
            (lift_of(e, settings), e.name) for e in active[week] if e.covers(name, category)
        ]
        relevant = sorted((r for r in relevant if r[0] > 0), reverse=True)
        lifts.append(relevant[0][0] if relevant else 0.0)
        names.append([r[1] for r in relevant])
    rows["event_lift"], rows["events"] = lifts, names

    factor = 1 + rows["event_lift"]
    for column in ("units", "high_units", "base_units", "base_high"):
        rows[column] = rows[column] * factor
    price, cost = rows["base_price"], rows["unit_cost"]
    rows["offer_price"] = (price * (1 - rows["discount"])).round(2)
    rows["extra_units"] = rows["units"] - rows["base_units"]
    moved = rows["extra_units"].clip(lower=0)
    rows["gross_margin"] = rows["units"] * (rows["offer_price"] - cost) - rows["base_units"] * (
        price - cost
    )
    rows["moved_margin"] = moved * (
        settings.cannibalisation * rows["other_margin"] + settings.pull_forward * (price - cost)
    )
    rows["net_margin"] = rows["gross_margin"] - rows["moved_margin"]
    rows["extra_revenue"] = (
        rows["units"] * rows["offer_price"]
        - rows["base_units"] * price
        - moved * (settings.cannibalisation * rows["other_price"] + settings.pull_forward * price)
    )
    rows["allowed"] = rows["offer_price"] >= cost * MIN_MARGIN
    return rows


def score(rows: pd.DataFrame, stock: pd.DataFrame, weeks: list[date], s: Settings) -> pd.DataFrame:
    """Priority score per row; the parts are scaled so the weights are comparable."""
    out = rows.merge(stock, on="product_id", how="left").fillna(
        {"stockout_share": 0.0, "overstock_share": 0.0, "stock_on_hand": 0}
    )

    def scaled(column: str) -> pd.Series:
        scale = float(out[column].abs().quantile(0.95)) or 1.0
        return out[column] / scale

    out["money_score"] = (
        s.weight_margin * scaled("net_margin")
        + s.weight_revenue * scaled("extra_revenue")
        + s.weight_volume * scaled("extra_units")
    )
    position = out["week_start"].map({w: i for i, w in enumerate(weeks)})
    out["week_index"] = position
    fresh_stock = (1 - position / STOCK_MATTERS_WEEKS).clip(lower=0)
    out["score"] = (
        out["money_score"]
        + s.weight_stock * fresh_stock * (out["overstock_share"] - out["stockout_share"])
        + s.weight_events * (out["event_lift"] / 0.3).clip(upper=1)
    )
    return out


def _best_options(rows: pd.DataFrame, pins: dict) -> dict:
    """(week, product) -> the row of the discount to use."""
    # Among allowed discounts the highest money score, on a tie the shallower one.
    # If none is allowed, the shallowest discount is shown.
    key = rows["money_score"].where(rows["allowed"], -rows["discount"])
    ordered = rows.assign(key=key).sort_values(
        ["allowed", "key", "discount"], ascending=[False, False, True]
    )
    first = ordered.drop_duplicates(["week_start", "product_id"]).drop(columns="key")
    best = {(r["week_start"], r["product_id"]): r for r in first.to_dict("records")}

    for (week, product), wanted in pins.items():
        if wanted is None:
            continue
        match = rows[
            (rows["week_start"] == week) & (rows["product_id"] == product)
            & (rows["discount"].round(2) == round(wanted, 2))
        ]  # fmt: skip
        if len(match):
            best[(week, product)] = match.iloc[0].to_dict()
    return best


class _Week:
    """The flyer being filled for one week."""

    def __init__(self, week: date, promoted: dict[int, set[date]]) -> None:
        self.week, self.promoted = week, promoted
        self.chosen: dict[int, str] = {}
        self.per_category: dict[str, int] = {}
        self.margin = 0.0

    def take(self, row: dict, status: str) -> None:
        self.chosen[row["product_id"]] = status
        self.per_category[row["category"]] = self.per_category.get(row["category"], 0) + 1
        self.margin += row["net_margin"]
        self.promoted.setdefault(row["product_id"], set()).add(self.week)


def draft(
    rows: pd.DataFrame,  # scored candidates
    weeks: list[date],
    history: pd.DataFrame,  # product_id, week_start, discount: past and already planned
    settings: Settings,
) -> list[dict]:
    pins = {(p.week_start, p.product_id): p.discount for p in settings.pins}
    pins = {k: v for k, v in pins.items() if k[0] in weeks}
    banned = {(b.week_start, b.product_id) for b in settings.bans}
    best = _best_options(rows, pins)

    promoted: dict[int, set[date]] = {}
    planned: dict[tuple[date, int], float] = {}
    for product, week, discount in history[["product_id", "week_start", "discount"]].itertuples(
        index=False
    ):
        if discount > 0:
            promoted.setdefault(int(product), set()).add(week)
            if week in weeks:
                planned[(week, int(product))] = float(discount)
    for week, product in pins:
        promoted.setdefault(product, set()).add(week)

    def too_soon(product: int, week: date) -> bool:
        span = timedelta(weeks=settings.cooldown_weeks)
        return any(other != week and abs(other - week) <= span
                   for other in promoted.get(product, ()))

    result = []
    for index, week in enumerate(weeks):
        options = [row for (w, _), row in best.items() if w == week]
        flyer = _Week(week, promoted)
        chosen = flyer.chosen
        reasons: dict[int, str] = {}
        warnings: list[str] = []

        fixed = {p for (w, p) in planned if w == week}
        for row in options:
            product = row["product_id"]
            if (week, product) in pins and product not in fixed:
                if too_soon(product, week):
                    warnings.append(f"{row['name']} is pinned although it was promoted recently.")
                if not row["allowed"]:
                    warnings.append(f"{row['name']} is pinned below cost + 5%.")
                if index < 2 and row["stockout_share"] > STOCKOUT_LIMIT:
                    warnings.append(f"{row['name']} is pinned although it may run out.")
                flyer.take(row, "pinned")

        for row in sorted(options, key=lambda r: -r["score"]):
            product = row["product_id"]
            if product in chosen or product in fixed:
                continue
            if (week, product) in banned or (None, product) in banned:
                reasons[product] = "Removed by you"
            elif too_soon(product, week):
                reasons[product] = f"Promoted within {settings.cooldown_weeks} week(s) of this one"
            elif not row["allowed"]:
                reasons[product] = "Every discount would go below cost + 5%"
            elif index < 2 and row["stockout_share"] > STOCKOUT_LIMIT:
                reasons[product] = "Likely to run out in most of the network"
            elif row["score"] <= 0:
                reasons[product] = "Does not pay off with these priorities"
            elif len(chosen) >= settings.size:
                reasons[product] = "Flyer is full"
            elif flyer.per_category.get(row["category"], 0) >= settings.max_per_category:
                reasons[product] = f"Category limit ({settings.max_per_category}) reached"
            elif (
                row["net_margin"] < 0
                and flyer.margin + row["net_margin"] < -settings.max_weekly_loss
            ):
                reasons[product] = "Would break the weekly loss limit"
            else:
                flyer.take(row, "picked")

        if flyer.margin < -settings.max_weekly_loss:
            warnings.append("Pinned items push this week past the loss limit.")
        if len(chosen) < min(settings.size, 6):
            cause = Counter(reasons.values()).most_common(1)
            detail = f" Most others: {cause[0][0].lower()}." if cause else ""
            warnings.append(f"Only {len(chosen)} new offer(s) could be added.{detail}")

        entries = []
        for row in options:
            product = row["product_id"]
            if product in fixed:
                status, reason = "planned", "Already on the promotion calendar"
                same = rows[(rows["week_start"] == week) & (rows["product_id"] == product)]
                gap = (same["discount"] - planned[(week, product)]).abs()
                row = same.loc[gap.idxmin()].to_dict()
            else:
                status = chosen.get(product, "blocked" if product in reasons else "available")
                reason = reasons.get(product, "")
            recent = any(
                0 < (week - other).days <= PRICE_MEMORY_DAYS for other in promoted.get(product, ())
            )
            entries.append({**row, "status": status, "reason": reason, "recent_promo": recent})
        result.append({"week_start": week, "entries": entries, "warnings": warnings})
    return result


def order_by(week: date, category: str, settings: Settings) -> date:
    lead = settings.lead_days_fresh if category in FRESH else settings.lead_days_other
    return week - timedelta(days=lead)


def stock_summary(risks: pd.DataFrame) -> pd.DataFrame:
    """Per product: stock in all branches and the share of volume short or in surplus."""
    weight = risks["forecast_4w"].clip(lower=0.1)
    frame = risks.assign(
        w=weight,
        short=weight * (risks["status"] == "stockout_risk"),
        surplus=weight * (risks["status"] == "overstock"),
    )
    total = frame.groupby("product_id")[["w", "short", "surplus", "stock_on_hand"]].sum()
    return pd.DataFrame(
        {
            "product_id": total.index,
            "stockout_share": (total["short"] / total["w"]).to_numpy(),
            "overstock_share": (total["surplus"] / total["w"]).to_numpy(),
            "stock_on_hand": total["stock_on_hand"].to_numpy().astype(np.int64),
        }
    )
