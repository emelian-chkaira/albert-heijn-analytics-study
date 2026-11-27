"""What every table of the database is, and where its data comes from.

Pure Python: no database. The list doubles as an allow-list, so the API can
only ever show these tables and nothing else.
"""

from dataclasses import dataclass

REAL = "real"
SIMULATED = "simulated"
MODEL = "model output"

MAX_PAGE_SIZE = 200
DEFAULT_PAGE_SIZE = 25


@dataclass(frozen=True)
class TableInfo:
    name: str
    feature: str
    origin: str
    one_row_is: str
    note: str


CATALOGUE: tuple[TableInfo, ...] = (
    TableInfo("stores", "catalog", REAL, "a branch",
              "Real Albert Heijn stores from OpenStreetMap (name, address, store number). "
              "The catchment type and customer share are my assumptions."),
    TableInfo("products", "catalog", REAL, "a product",
              "Real product names, brands, sizes and Nutri-Scores from Open Food Facts. "
              "18 of 53 have a real shelf price; the rest are estimated. Unit cost is simulated."),
    TableInfo("customers", "sales", SIMULATED, "a shopper and their home branch",
              "Invented shoppers. No real person is in this data."),
    TableInfo("planner_demand", "planner", MODEL, "a product in a coming week at one discount",
              "Predicted units of all branches together for the next 12 weeks; the flyer "
              "planner builds its drafts from these."),
    TableInfo("promo_calendar", "sales", SIMULATED, "a product on promotion in a week",
              "The simulated promotion plan, including 4 weeks into the future."),
    TableInfo("transactions", "sales", SIMULATED, "one line of a receipt",
              "Simulated purchases of the simulated shoppers, at real or estimated prices."),
    TableInfo("weekly_sales", "sales", SIMULATED, "units of a product in a branch in a week",
              "The receipts added up. This is what the forecast learns from."),
    TableInfo("forecasts", "forecasting", MODEL, "a prediction for a branch, product and week",
              "Output of the demand model: a point forecast and an 80% range."),
    TableInfo("forecast_metrics", "forecasting", MODEL, "the error of one method at one horizon",
              "The backtest: the model against three simple baselines."),
    TableInfo("inventory_risks", "forecasting", MODEL,
              "stock against forecast per branch and product",
              "Weeks of cover. The stock on hand itself is simulated."),
    TableInfo("segments", "segmentation", MODEL, "a customer segment and its profile",
              "k-means clusters with names derived from their strongest traits."),
    TableInfo("customer_features", "segmentation", MODEL,
              "a shopper's behaviour numbers and segment",
              "The 16 numbers each customer is described by, plus their segment."),
    TableInfo("offers", "offers", MODEL, "one personal offer for one customer",
              "Ranked by the learned propensity model, with a written reason."),
    TableInfo("customer_flyer", "offers", MODEL,
              "a flyer product in one customer's personal order",
              "The 6 flyer items that fit this customer best, in order."),
    TableInfo("flyer_items", "flyer", MODEL, "a product in this week's flyer",
              "The suggested discount, expected effect and the whole discount ladder."),
    TableInfo("flyer_orders", "flyer", MODEL, "units a branch should add for one flyer product",
              "High-demand forecast minus stock on hand."),
    TableInfo("doc_chunks", "assistant", MODEL, "a passage of the project documentation",
              "The README and journal cut into chunks, with embedding vectors for search."),
    TableInfo("reports", "shared", MODEL, "a JSON diagnostics document",
              "Backtest, segmentation, offers and flyer reports shown on the quality page."),
)

BY_NAME = {t.name: t for t in CATALOGUE}


def clamp_page(page: int, size: int) -> tuple[int, int]:
    """Keep a requested page inside sane limits (page counts from 1)."""
    return max(page, 1), min(max(size, 1), MAX_PAGE_SIZE)
