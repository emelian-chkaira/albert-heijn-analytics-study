"""The analysis datasets: wide, ready-to-query tables built from the shop's data."""

from dataclasses import dataclass


@dataclass(frozen=True)
class DatasetSpec:
    key: str
    title: str
    one_row_is: str
    note: str


BUILTIN: tuple[DatasetSpec, ...] = (
    DatasetSpec("sales_lines", "Receipt lines", "one product on one receipt",
                "Simulated purchases joined with branch and product details. margin uses a "
                "simulated unit cost."),
    DatasetSpec("baskets", "Baskets", "one shop visit",
                "Receipt lines added up per customer, branch and day."),
    DatasetSpec("weekly_product", "Weekly product sales", "a product in a branch in a week",
                "Units, price and discount, including weeks with no sales."),
    DatasetSpec("customers", "Customers", "one shopper",
                "Behaviour measured up to 8 weeks before the data ends. 'lapsed' says whether a "
                "then-active customer stayed away afterwards (empty if they had already "
                "stopped). 'segment' was fitted on the whole period."),
)

# Columns that already contain information about an outcome, so using them to
# predict it would be cheating ("leakage").
LEAKS = {("customers", "lapsed"): ("segment",)}
