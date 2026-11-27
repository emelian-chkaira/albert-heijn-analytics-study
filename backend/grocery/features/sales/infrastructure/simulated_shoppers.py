"""Adapter: a simulation that plays the role of the retailer's receipt data.

Why simulated: no retailer publishes who bought what. The stores and products
are real (see the catalog feature); the shoppers are not. Because this class
implements the ``ShopperSource`` port, a class that reads real receipts from a
file or a data warehouse could replace it without touching any other code.

The simulation is a small model of shopping behaviour, not random noise:

  * every customer has an archetype (young family, deal hunter, ...) that sets
    how often they visit, how much they buy and which categories they like;
  * on top of that, personal taste comes from a few shared "taste dimensions";
  * seasonal products sell more in their season, plant-based products grow;
  * promotions lift demand, and lift it more for price-sensitive customers;
  * some customers join late, some stop coming, some drop a favourite product,
    most discover new products.

Everything is driven by one seed, so the same settings always give the same data.
"""

from dataclasses import dataclass
from datetime import date

import numpy as np
import pandas as pd

from grocery.features.sales.application.ports import SalesData


@dataclass(frozen=True)
class SimulationConfig:
    n_customers: int = 3600
    n_weeks: int = 104
    future_weeks: int = 4  # the promo calendar is known this far ahead
    seed: int = 42
    last_week_start: date = date(2026, 11, 2)  # a Monday


# "cat" and "tier" multiply the base popularity of a product for that archetype.
ARCHETYPES = {
    "young_family": dict(
        share=0.18, visit=0.90, items=14, sens=0.50, weekend=0.55,
        cat={"Breakfast": 4.0, "Dairy & eggs": 1.8, "Bakery": 1.5, "Pantry": 1.4,
             "Ready meals": 0.5},
        tier={},
    ),
    "deal_hunter": dict(
        share=0.20, visit=0.80, items=9, sens=0.95, weekend=0.40,
        cat={"Pantry": 1.8, "Snacks": 1.3, "Breakfast": 0.8},
        tier={"value": 2.4, "premium": 0.25},
    ),
    "health_conscious": dict(
        share=0.17, visit=0.85, items=8, sens=0.30, weekend=0.35,
        cat={"Produce": 2.8, "Dairy & eggs": 1.3, "Plant-based": 1.4, "Snacks": 0.4,
             "Meat & fish": 0.7, "Ready meals": 0.4, "Breakfast": 0.8},
        tier={},
    ),
    "plant_based": dict(
        share=0.12, visit=0.80, items=7, sens=0.35, weekend=0.35,
        cat={"Plant-based": 8.0, "Produce": 2.0, "Meat & fish": 0.02, "Dairy & eggs": 0.3,
             "Breakfast": 0.8},
        tier={},
    ),
    "premium_foodie": dict(
        share=0.13, visit=0.70, items=7, sens=0.10, weekend=0.60,
        cat={"Meat & fish": 1.8, "Beverages": 1.5, "Breakfast": 0.6, "Ready meals": 0.5},
        tier={"premium": 4.5, "value": 0.4},
    ),
    "convenience_single": dict(
        share=0.20, visit=0.55, items=4, sens=0.40, weekend=0.20,
        cat={"Ready meals": 5.0, "Snacks": 2.0, "Beverages": 1.8, "Bakery": 1.3,
             "Pantry": 0.5, "Breakfast": 0.5},
        tier={},
    ),
}  # fmt: skip


# Who lives around a branch: multipliers on each archetype's share (1.0 = unchanged).
CATCHMENT_TILT = {
    "metropolitan": {"premium_foodie": 1.8, "convenience_single": 1.5, "health_conscious": 1.3,
                     "young_family": 0.6, "deal_hunter": 0.8},
    "student": {"convenience_single": 1.8, "deal_hunter": 1.6, "plant_based": 1.3,
                "young_family": 0.4, "premium_foodie": 0.6},
    "family": {"young_family": 1.9, "convenience_single": 0.6, "premium_foodie": 0.8},
    "regional": {"deal_hunter": 1.2, "premium_foodie": 0.8, "plant_based": 0.7},
}  # fmt: skip


def _season_matrix(week_of_year: np.ndarray, seasons: list[str | None]) -> np.ndarray:
    """Demand multiplier per (week, product) from the time of year."""
    out = np.ones((len(week_of_year), len(seasons)))
    for j, season in enumerate(seasons):
        if season == "summer":  # peaks around week 28 (mid July)
            out[:, j] = 1 + 0.55 * np.cos(2 * np.pi * (week_of_year - 28) / 52)
        elif season == "winter":  # peaks around week 2 (January)
            out[:, j] = 1 + 0.55 * np.cos(2 * np.pi * (week_of_year - 2) / 52)
        elif season == "holiday":  # December spike
            out[:, j] = np.where(week_of_year >= 50, 1.8, 1.0)
    return out


class SimulatedShoppers:
    def __init__(self, config: SimulationConfig | None = None) -> None:
        self.config = config or SimulationConfig()

    def load(self, stores: pd.DataFrame, products: pd.DataFrame) -> SalesData:
        cfg = self.config
        rng = np.random.default_rng(cfg.seed)
        C, W, P = cfg.n_customers, cfg.n_weeks, len(products)

        # ------------------------------------------------------------- calendar
        weeks_all = pd.date_range(
            end=pd.Timestamp(cfg.last_week_start) + pd.Timedelta(weeks=cfg.future_weeks),
            periods=W + cfg.future_weeks,
            freq="7D",
        )
        weeks = weeks_all[:W]
        week_of_year = weeks.isocalendar().week.to_numpy().astype(int)
        is_holiday = week_of_year >= 51

        season = _season_matrix(week_of_year, products["season"].tolist())
        # Plant-based products grow about 25% per year: a slow trend to learn.
        trend = np.ones((W, P))
        plant = (products["category"] == "Plant-based").to_numpy()
        trend[:, plant] = 1 + 0.25 * (np.arange(W)[:, None] / 52)

        # Promotions: each product is discounted in roughly 12% of weeks.
        promo = np.where(
            rng.random((W + cfg.future_weeks, P)) < 0.12,
            rng.choice([0.15, 0.20, 0.25], size=(W + cfg.future_weeks, P)),
            0.0,
        )

        # ------------------------------------------------------------ customers
        names = list(ARCHETYPES)
        arch = [ARCHETYPES[n] for n in names]
        # Each customer picks a home branch first; the branch's catchment then tilts
        # which kind of shopper they are (students near a student city centre, ...).
        store_pos = rng.choice(len(stores), size=C, p=stores["customer_share"])
        home_store = stores["id"].to_numpy()[store_pos]
        base = np.array([a["share"] for a in arch])
        tilt = np.array(
            [[CATCHMENT_TILT.get(c, {}).get(n, 1.0) for n in names] for c in stores["catchment"]]
        )
        odds = base[None, :] * tilt
        cumulative = (odds / odds.sum(axis=1, keepdims=True)).cumsum(axis=1)[store_pos]
        arch_idx = np.minimum((rng.random(C)[:, None] > cumulative).sum(axis=1), len(names) - 1)

        def per_customer(key: str) -> np.ndarray:
            return np.array([a[key] for a in arch])[arch_idx]

        # Individual variation around the archetype averages.
        visit_p = np.clip(per_customer("visit") + rng.normal(0, 0.07, C), 0.15, 0.98)
        items_mean = per_customer("items") * rng.lognormal(0, 0.2, C)
        sens = np.clip(per_customer("sens") + rng.normal(0, 0.1, C), 0.0, 1.0)
        weekend_p = np.clip(per_customer("weekend") + rng.normal(0, 0.1, C), 0.02, 0.95)

        # 20% of customers join during the first 60% of the period; 10% lapse near the end.
        join_week = np.where(rng.random(C) < 0.2, rng.integers(0, int(W * 0.6), C), 0)
        lapse_week = np.where(rng.random(C) < 0.10, rng.integers(W - 20, W - 3, C), W)

        # Product preference = popularity x archetype taste x personal taste.
        cat_mult = np.array([[a["cat"].get(c, 1.0) for c in products["category"]] for a in arch])
        tier_mult = np.array([[a["tier"].get(t, 1.0) for t in products["tier"]] for a in arch])
        # Personal taste comes from a few hidden dimensions shared by all customers
        # (think sweet tooth, cooks from scratch) plus a little individual noise.
        # Shared structure is what lets a recommender learn "buyers of X also buy Y".
        n_tastes = 5
        taste = rng.normal(0, 1, (C, n_tastes)) @ rng.normal(0, 1, (n_tastes, P))
        personal = np.exp(0.55 * taste / np.sqrt(n_tastes) + rng.normal(0, 0.25, (C, P)))
        pref = (
            products["popularity"].to_numpy()[None, :]
            * cat_mult[arch_idx]
            * tier_mult[arch_idx]
            * personal
        )
        # Everyone has a repertoire: about 30% of products they almost never buy.
        pref *= np.where(rng.random((C, P)) < 0.30, 0.03, 1.0)
        pref /= pref.sum(axis=1, keepdims=True)

        customers = pd.DataFrame(
            {
                "id": np.arange(1, C + 1),
                "home_store_id": home_store,
                "true_archetype": np.array(names)[arch_idx],
            }
        )

        # --------------------------------------------------------------- visits
        week_grid = np.arange(W)[None, :]
        active = (week_grid >= join_week[:, None]) & (week_grid < lapse_week[:, None])
        p_visit = np.clip(visit_p[:, None] * np.where(is_holiday, 1.1, 1.0)[None, :], 0, 0.99)
        c_idx, w_idx = np.nonzero((rng.random((C, W)) < p_visit) & active)

        # Attractiveness of each product for this customer in this week.
        promo_lift = 1 + (promo[w_idx] / 0.20) * (0.2 + 1.2 * sens[c_idx])[:, None]
        weights = pref[c_idx] * season[w_idx] * trend[w_idx] * promo_lift

        # Half of the customers drop up to two favourite products at some point.
        for _ in range(2):
            drops = rng.random(C) < 0.5
            drop_product = (pref * rng.random((C, P))).argmax(axis=1)
            drop_week = rng.integers(int(W * 0.4), W - 6, C)
            rows = np.nonzero(drops[c_idx] & (w_idx >= drop_week[c_idx]))[0]
            weights[rows, drop_product[c_idx[rows]]] *= 0.02

        # Discovery: most customers start buying a few products that fit their
        # taste but that they did not buy before. This is what a cross-sell offer
        # tries to trigger, and what the offer evaluation tries to predict.
        for _ in range(3):
            finds = rng.random(C) < 0.7
            find_product = (pref * rng.random((C, P))).argmax(axis=1)
            find_week = rng.integers(int(W * 0.3), int(W * 1.15), C)
            rows = np.nonzero(finds[c_idx] & (w_idx < find_week[c_idx]))[0]
            weights[rows, find_product[c_idx[rows]]] *= 0.02

        # Basket size grows when the week is attractive (season, promotions); the
        # basket is then split over products with one multinomial draw per visit.
        attract = weights.sum(axis=1)
        n_items = np.maximum(1, rng.poisson(items_mean[c_idx] * attract))
        counts = rng.multinomial(n_items, weights / attract[:, None])

        v_idx, p_idx = np.nonzero(counts)
        line_c, line_w = c_idx[v_idx], w_idx[v_idx]

        # Day of the week and store are decided once per visit.
        n_visits = len(c_idx)
        weekend = rng.random(n_visits) < weekend_p[c_idx]
        day = np.where(weekend, rng.integers(5, 7, n_visits), rng.integers(0, 5, n_visits))
        at_home = rng.random(n_visits) < 0.92
        visit_store = np.where(at_home, home_store[c_idx], rng.choice(stores["id"], n_visits))

        discount = promo[line_w, p_idx]
        week_start = weeks.to_numpy()[line_w]
        transactions = pd.DataFrame(
            {
                "customer_id": line_c + 1,
                "store_id": visit_store[v_idx],
                "product_id": products["id"].to_numpy()[p_idx],
                "date": week_start + day[v_idx].astype("timedelta64[D]"),
                "week_start": week_start,
                "quantity": counts[v_idx, p_idx],
                "unit_price": np.round(
                    products["base_price"].to_numpy()[p_idx] * (1 - discount), 2
                ),
                "on_promo": discount > 0,
            }
        )

        promo_w, promo_p = np.nonzero(promo)
        promo_calendar = pd.DataFrame(
            {
                "product_id": products["id"].to_numpy()[promo_p],
                "week_start": weeks_all.to_numpy()[promo_w],
                "discount": promo[promo_w, promo_p],
            }
        )
        return SalesData(customers, transactions, promo_calendar)
