"""The batch pipeline: open data -> receipts -> forecast -> segments -> offers -> datasets.

    uv run python -m grocery.pipeline.run                 # full size
    uv run python -m grocery.pipeline.run --customers 300 # smaller and faster
    uv run python -m grocery.pipeline.run --if-empty      # skip if data exists

This file is a COMPOSITION ROOT: the one place that knows the concrete classes
(SQL repositories, the scikit-learn model, the simulation) and hands them to the
use cases. Every run rebuilds all tables, so it is safe to run again.
"""

import argparse
import time
from datetime import UTC, datetime
from pathlib import Path

from sqlalchemy import Engine, inspect, select

import grocery.features.assistant.infrastructure.orm  # noqa: F401  (registers the doc_chunks table)
from grocery.features.catalog.application.build_catalog import BuildCatalog
from grocery.features.catalog.infrastructure.repository import SqlCatalogRepository
from grocery.features.catalog.infrastructure.snapshot_source import SnapshotOpenData
from grocery.features.flyer.application.use_cases import BuildFlyer
from grocery.features.flyer.infrastructure.repository import SqlFlyerRepository
from grocery.features.forecasting.application.use_cases import (
    AssessStockRisk,
    BacktestForecast,
    TrainAndForecast,
    build_features,
)
from grocery.features.forecasting.infrastructure.model_store import JoblibModelStore
from grocery.features.forecasting.infrastructure.repository import SqlForecastRepository
from grocery.features.forecasting.infrastructure.simulated_stock import SimulatedStock
from grocery.features.forecasting.infrastructure.sklearn_model import GradientBoostingDemandModel
from grocery.features.kpis.infrastructure.board import prepare_user_tables
from grocery.features.offers.application.use_cases import (
    BuildOffers,
    EvaluateOfferRanking,
    PersonaliseFlyer,
)
from grocery.features.offers.infrastructure.repository import SqlOfferRepository
from grocery.features.offers.infrastructure.sklearn_propensity import GradientBoostingPropensity
from grocery.features.planner.application.use_cases import PLAN_WEEKS, BuildPlanningDemand
from grocery.features.planner.infrastructure.repository import SqlPlannerRepository
from grocery.features.sales.application.load_sales import LoadSales
from grocery.features.sales.infrastructure.repository import SqlSalesRepository
from grocery.features.sales.infrastructure.simulated_shoppers import (
    SimulatedShoppers,
    SimulationConfig,
)
from grocery.features.segmentation.application.use_cases import SegmentCustomers
from grocery.features.segmentation.infrastructure.kmeans_engine import KMeansEngine
from grocery.features.segmentation.infrastructure.repository import SqlSegmentRepository
from grocery.features.warehouse.application.build_marts import BuildMarts
from grocery.features.warehouse.infrastructure.store import DatasetStore
from grocery.shared.config import get_settings
from grocery.shared.database import Base, get_engine
from grocery.shared.reports import ReportRow, save_reports

# Raise this number when tables change. A database built by an older version is
# then rebuilt instead of being skipped by --if-empty (and failing on a missing table).
SCHEMA_VERSION = 7


def already_loaded(engine: Engine) -> bool:
    if not inspect(engine).has_table("reports"):
        return False
    with engine.connect() as connection:
        run_info = connection.execute(
            select(ReportRow.payload).where(ReportRow.key == "run")
        ).scalar()
    return bool(run_info) and run_info.get("schema_version") == SCHEMA_VERSION


def run(
    config: SimulationConfig,
    engine: Engine | None = None,
    artifacts_dir: Path | None = None,
    open_data_dir: Path | None = None,
) -> dict:
    settings = get_settings()
    engine = engine or get_engine()
    model_store = JoblibModelStore(artifacts_dir or settings.artifacts_dir)
    timings: dict[str, float] = {}

    def done(name: str, started: float) -> None:
        timings[name] = round(time.perf_counter() - started, 1)
        print(f"  done: {name} ({timings[name]}s)")

    # Fresh schema. Every feature's tables hang off the same Base.
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)

    # 1. Catalog: real stores and products from public data ------------------
    t = time.perf_counter()
    catalog = BuildCatalog(SnapshotOpenData(open_data_dir or settings.open_data_dir)).execute()
    SqlCatalogRepository(engine).save(catalog.stores, catalog.products)
    done("build catalog", t)

    # 2. Sales: receipts (simulated shoppers) and weekly aggregation ---------
    t = time.perf_counter()
    sales = LoadSales(SimulatedShoppers(config)).execute(catalog.stores, catalog.products)
    SqlSalesRepository(engine).save(sales.data, sales.weekly)
    done("load sales", t)

    # 3. Forecast -------------------------------------------------------------
    t = time.perf_counter()
    features = build_features(sales.weekly, sales.data.promo_calendar, catalog.products)
    backtest = BacktestForecast(GradientBoostingDemandModel).execute(features)
    done("backtest forecast", t)

    t = time.perf_counter()
    forecasts = TrainAndForecast(GradientBoostingDemandModel, model_store).execute(features)
    risks = AssessStockRisk(SimulatedStock()).execute(forecasts, sales.weekly)
    SqlForecastRepository(engine).save(forecasts, backtest.metrics, risks)
    done("train and forecast", t)

    # 3b. Weekly flyer: which products to promote next week, and how deep ----
    t = time.perf_counter()
    flyer = BuildFlyer(model_store).execute(catalog.products, risks, sales.data.promo_calendar)
    done("build flyer", t)

    # 3c. Flyer planner: demand for the next 12 weeks, and how far to trust it
    t = time.perf_counter()
    long_range = build_features(
        sales.weekly, sales.data.promo_calendar, catalog.products,
        horizons=tuple(range(1, PLAN_WEEKS + 1)),
    )
    long_test = BacktestForecast(GradientBoostingDemandModel).execute(long_range)
    SqlPlannerRepository(engine).save(
        BuildPlanningDemand(GradientBoostingDemandModel).execute(long_range)
    )
    wape = long_test.metrics.set_index(["model", "horizon"])["wape"]
    planner_report = {
        "accuracy": [
            {"weeks_ahead": h, "wape": float(wape["model", h]),
             "naive_wape": float(wape["naive_last_week", h])}
            for h in range(1, PLAN_WEEKS + 1)
        ]
    }
    done("plan ahead", t)

    # 4. Segments -------------------------------------------------------------
    t = time.perf_counter()
    segmentation = SegmentCustomers(KMeansEngine()).execute(
        sales.data.transactions, catalog.products, sales.data.customers
    )
    SqlSegmentRepository(engine).save(segmentation.segments, segmentation.customers)
    done("segment customers", t)

    # 5. Offers: uses the output of forecasting (stock) and segmentation ------
    t = time.perf_counter()
    offer_test = EvaluateOfferRanking(GradientBoostingPropensity).execute(
        sales.data.transactions, catalog.products, segmentation.customers
    )
    offers = BuildOffers(GradientBoostingPropensity).execute(
        sales.data.transactions,
        catalog.products,
        segmentation.customers,
        segmentation.segments,
        home_store=sales.data.customers.set_index("id")["home_store_id"],
        promo_calendar=sales.data.promo_calendar,
        stock_risks=risks,
        flyer_products=frozenset(int(p) for p in flyer.items["product_id"]),
    )
    customer_flyer = PersonaliseFlyer().execute(
        sales.data.transactions, catalog.products, segmentation.customers, flyer.items
    )
    SqlOfferRepository(engine).save(offers, customer_flyer)
    SqlFlyerRepository(engine).save(flyer.items, flyer.orders, flyer.week_start)
    done("build offers", t)

    # 6. Analysis datasets (Parquet) for the lab, the outlook and the KPIs ----
    t = time.perf_counter()
    store = DatasetStore(artifacts_dir or settings.artifacts_dir)
    segment_names = segmentation.segments.set_index("id")["name"]
    BuildMarts(store).execute(
        stores=catalog.stores,
        products=catalog.products,
        transactions=sales.data.transactions,
        weekly=sales.weekly,
        promo_calendar=sales.data.promo_calendar,
        segments=segmentation.customers.assign(
            segment=segmentation.customers["segment_id"].map(segment_names)
        )[["customer_id", "segment"]],
    )
    prepare_user_tables(engine, store)  # KPIs and pins; never dropped
    done("build analysis datasets", t)

    reports = {
        "forecast": backtest.report,
        "segmentation": segmentation.report,
        "offers": offer_test,
        "flyer": flyer.report,
        "planner": planner_report,
        "run": {
            "schema_version": SCHEMA_VERSION,
            "finished_at": datetime.now(UTC).isoformat(timespec="seconds"),
            "customers": config.n_customers,
            "weeks": config.n_weeks,
            "seed": config.seed,
            "stores": int(len(catalog.stores)),
            "products": int(len(catalog.products)),
            "real_prices": int((catalog.products["price_source"] == "open_prices").sum()),
            "transaction_lines": int(len(sales.data.transactions)),
            "last_week_start": str(config.last_week_start),
            "timings_seconds": timings,
        },
    }
    save_reports(engine, reports)
    return reports


def main() -> None:
    defaults = SimulationConfig()
    parser = argparse.ArgumentParser(description="Run the whole data and model pipeline.")
    parser.add_argument("--customers", type=int, default=defaults.n_customers)
    parser.add_argument("--weeks", type=int, default=defaults.n_weeks)
    parser.add_argument("--seed", type=int, default=defaults.seed)
    parser.add_argument("--if-empty", action="store_true", help="skip when data already exists")
    args = parser.parse_args()

    marts_ready = DatasetStore(get_settings().artifacts_dir).ready()
    if args.if_empty and already_loaded(get_engine()) and marts_ready:
        print("Data already loaded, skipping pipeline.")
        return

    print("Running pipeline...")
    reports = run(SimulationConfig(n_customers=args.customers, n_weeks=args.weeks, seed=args.seed))
    run_info, offers = reports["run"], reports["offers"]
    print(f"Products: {run_info['products']} ({run_info['real_prices']} with a real shelf price)")
    print(f"Receipt lines: {run_info['transaction_lines']:,}")
    print(f"Range coverage: {reports['forecast']['interval_coverage']:.1%} (target 80%)")
    print(f"Segments: {reports['segmentation']['chosen_k']}")
    print(f"Offer hit rate: {offers['hit_rate_model']:.1%} "
          f"(most popular products: {offers['hit_rate_most_popular']:.1%})")  # fmt: skip


if __name__ == "__main__":
    main()
