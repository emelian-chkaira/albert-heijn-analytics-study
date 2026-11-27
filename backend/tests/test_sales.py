import pandas as pd
import pytest

from grocery.features.catalog.application.build_catalog import BuildCatalog
from grocery.features.catalog.infrastructure.snapshot_source import SnapshotOpenData
from grocery.features.sales.application.load_sales import LoadSales
from grocery.features.sales.infrastructure.simulated_shoppers import (
    SimulatedShoppers,
    SimulationConfig,
)
from grocery.shared.config import get_settings

SMALL = SimulationConfig(n_customers=120, n_weeks=60, seed=3)


@pytest.fixture(scope="module")
def catalog():
    return BuildCatalog(SnapshotOpenData(get_settings().open_data_dir)).execute()


@pytest.fixture(scope="module")
def sales(catalog):
    return LoadSales(SimulatedShoppers(SMALL)).execute(catalog.stores, catalog.products)


def test_same_seed_gives_same_data(catalog, sales):
    again = SimulatedShoppers(SMALL).load(catalog.stores, catalog.products)
    pd.testing.assert_frame_equal(sales.data.transactions, again.transactions)


def test_different_seed_gives_different_data(catalog, sales):
    other = SimulatedShoppers(SimulationConfig(n_customers=120, n_weeks=60, seed=4))
    assert len(other.load(catalog.stores, catalog.products).transactions) != len(
        sales.data.transactions
    )


def test_transactions_are_valid(catalog, sales):
    tx = sales.data.transactions
    assert (tx["quantity"] >= 1).all()
    assert (tx["unit_price"] > 0).all()
    assert tx["week_start"].dt.day_of_week.eq(0).all()  # weeks start on Monday
    assert ((tx["date"] - tx["week_start"]).dt.days.between(0, 6)).all()
    assert tx["customer_id"].isin(sales.data.customers["id"]).all()
    assert tx["product_id"].isin(catalog.products["id"]).all()
    assert tx["week_start"].max().date() == SMALL.last_week_start


def test_promo_calendar_covers_the_future(sales):
    last = pd.Timestamp(SMALL.last_week_start)
    assert sales.data.promo_calendar["week_start"].max() > last


def test_weekly_grid_is_complete_and_keeps_all_units(catalog, sales):
    weekly = sales.weekly
    assert len(weekly) == len(catalog.stores) * len(catalog.products) * SMALL.n_weeks
    assert weekly["units"].sum() == sales.data.transactions["quantity"].sum()
    assert not weekly.duplicated(["store_id", "product_id", "week_start"]).any()
