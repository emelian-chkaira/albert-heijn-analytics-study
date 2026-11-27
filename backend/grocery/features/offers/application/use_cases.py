"""Use cases of the offers feature."""

from collections.abc import Callable

import numpy as np
import pandas as pd

from grocery.features.offers.application.ports import PropensityModel
from grocery.features.offers.domain.evaluation import evaluate_ranking
from grocery.features.offers.domain.features import (
    FEATURE_NAMES,
    LABEL_WEEKS,
    Window,
    build_window,
    training_arrays,
)
from grocery.features.offers.domain.flyer_match import rank_flyer
from grocery.features.offers.domain.policy import build_offers

TRAIN_WINDOWS = 3  # how many past 4-week windows the model learns from


def _training_windows(
    transactions, customer_ids, product_ids, segment_of, products, last: pd.Timestamp
) -> list[Window]:
    """Windows cut 4, 8 and 12 weeks before ``last``: their answers lie before ``last``."""
    return [
        build_window(
            transactions, customer_ids, product_ids, segment_of, products,
            last - pd.Timedelta(weeks=LABEL_WEEKS * k),
        )
        for k in range(1, TRAIN_WINDOWS + 1)
    ]  # fmt: skip


def _fit(factory: Callable[[], PropensityModel], windows: list[Window]):
    model = factory()
    features, bought = training_arrays(windows)
    model.fit(features, bought)
    return model, len(bought), float(bought.mean())


def _frames(products: pd.DataFrame, customers: pd.DataFrame):
    ordered = customers.sort_values("customer_id")
    by_id = products.set_index("id").sort_index()
    return ordered["customer_id"].to_numpy(), by_id.index.to_numpy(), by_id, ordered


class EvaluateOfferRanking:
    """Offline test: would customers have bought what we recommend?"""

    def __init__(self, model_factory: Callable[[], PropensityModel]) -> None:
        self._factory = model_factory

    def execute(
        self, transactions: pd.DataFrame, products: pd.DataFrame, customers: pd.DataFrame
    ) -> dict:
        customer_ids, product_ids, by_id, ordered = _frames(products, customers)
        segment_of = ordered["segment_id"].to_numpy()
        test_cut = transactions["week_start"].max() - pd.Timedelta(weeks=LABEL_WEEKS)

        test = build_window(transactions, customer_ids, product_ids, segment_of, by_id, test_cut)
        train = _training_windows(
            transactions, customer_ids, product_ids, segment_of, by_id, test_cut
        )
        model, rows, positive_rate = _fit(self._factory, train)
        scores = model.predict(test.matrix).reshape(test.eligible.shape)
        result = evaluate_ranking(test, scores)
        result |= {
            "training_rows": rows,
            "training_positive_rate": positive_rate,
            "features": FEATURE_NAMES,
        }
        return result


class BuildOffers:
    """Create up to three offers per customer for next week."""

    def __init__(self, model_factory: Callable[[], PropensityModel]) -> None:
        self._factory = model_factory

    def execute(
        self,
        transactions: pd.DataFrame,
        products: pd.DataFrame,
        customers: pd.DataFrame,  # output of the segmentation feature
        segments: pd.DataFrame,
        home_store: pd.Series,
        promo_calendar: pd.DataFrame,
        stock_risks: pd.DataFrame,  # output of the forecasting feature
        flyer_products: frozenset[int] = frozenset(),  # output of the flyer feature
    ) -> pd.DataFrame:
        customer_ids, product_ids, by_id, ordered = _frames(products, customers)
        segment_of = ordered["segment_id"].to_numpy()
        last = transactions["week_start"].max()

        # Learn from the last three labelled windows, then score today's window.
        train = _training_windows(transactions, customer_ids, product_ids, segment_of, by_id, last)
        model, _, _ = _fit(self._factory, train)
        today = build_window(transactions, customer_ids, product_ids, segment_of, by_id)
        propensity = model.predict(today.matrix).reshape(today.eligible.shape)

        return build_offers(
            transactions,
            products,
            customers,
            segment_names=segments.set_index("id")["name"],
            home_store=home_store,
            promo_calendar=promo_calendar,
            stock_status=stock_risks.set_index(["store_id", "product_id"])["status"].to_dict(),
            propensity=np.asarray(propensity),
            flyer_products=flyer_products,
        )


class PersonaliseFlyer:
    """Put the flyer items that fit each customer first."""

    def execute(
        self,
        transactions: pd.DataFrame,
        products: pd.DataFrame,
        customers: pd.DataFrame,
        flyer: pd.DataFrame,  # product_id, discount, offer_price
    ) -> pd.DataFrame:
        ordered = customers.sort_values("customer_id")
        return rank_flyer(
            transactions,
            ordered["customer_id"].to_numpy(),
            products["id"].sort_values().to_numpy(),
            ordered["segment_id"].to_numpy(),
            flyer,
        )
