"""The business measures, defined once so every page calculates them the same way."""

from dataclasses import dataclass

from grocery.shared.errors import InvalidRequestError


@dataclass(frozen=True)
class Metric:
    key: str
    label: str
    sql: str  # an aggregate over the sales_lines dataset
    unit: str  # eur | pct | count
    additive: bool  # can daily values be added up?


METRICS = {
    m.key: m
    for m in (
        Metric("revenue", "Revenue", "sum(revenue)", "eur", True),
        Metric("margin", "Gross margin", "sum(margin)", "eur", True),
        Metric("units", "Units sold", "sum(quantity)", "count", True),
        Metric("baskets", "Baskets", "count(DISTINCT basket_id)", "count", True),
        Metric("margin_pct", "Gross margin %",
               "sum(margin) / nullif(sum(revenue), 0) * 100", "pct", False),
        Metric("basket_value", "Average basket value",
               "sum(revenue) / nullif(count(DISTINCT basket_id), 0)", "eur", False),
        Metric("active_customers", "Active customers",
               "count(DISTINCT customer_id)", "count", False),
        Metric("promo_share", "Promotion share of revenue",
               "coalesce(sum(revenue) FILTER (WHERE on_promo), 0) / nullif(sum(revenue), 0) * 100",
               "pct", False),
    )
}

# Columns a user may split or filter the measures by.
DIMENSIONS = ("category", "branch", "city", "catchment", "tier", "brand", "product")


def metric(key: str) -> Metric:
    if key not in METRICS:
        raise InvalidRequestError(f"Unknown measure '{key}'. Choose from: {', '.join(METRICS)}")
    return METRICS[key]


def where(filters: dict[str, str | None]) -> tuple[str, list]:
    """A WHERE clause for equality filters on known dimensions (values are parameters)."""
    clauses, params = [], []
    for column, value in filters.items():
        if value:
            if column not in DIMENSIONS:
                raise InvalidRequestError(f"Cannot filter by '{column}'")
            clauses.append(f"{column} = ?")
            params.append(value)
    return ("WHERE " + " AND ".join(clauses)) if clauses else "", params
