"""Customer, product, monitoring, reporting and planning analyses."""

import pandas as pd

from grocery.features.lab.domain.registry import Param, analysis
from grocery.features.lab.infrastructure.suite.params import CUSTOMER, DATE, ITEM, VALUE
from grocery.features.warehouse.infrastructure.duck import Warehouse
from grocery.shared.artifacts import chart, heatmap, result, table
from grocery.shared.errors import InvalidRequestError

LINES = {"date_column": "date", "value_column": "revenue"}


@analysis(
    title="RFM customer segmentation", category="Customers", dataset="sales_lines",
    description="Group customers by how recently, how often and how much they buy.",
    params=(CUSTOMER, DATE, VALUE),
    example={"customer_column": "customer_id", **LINES},
)
def rfm(db: Warehouse, customer_column: str, date_column: str, value_column: str) -> dict:
    customer, date = db.column(customer_column), db.column(date_column, "date")
    value = db.column(value_column, "number")
    segments = db.fetch(f"""
        WITH c AS (
          SELECT {customer} AS id, max({date}) AS last_seen,
                 count(DISTINCT CAST({date} AS DATE)) AS frequency,
                 sum({value})::DOUBLE AS monetary
          FROM data WHERE {customer} IS NOT NULL AND {date} IS NOT NULL GROUP BY 1),
        s AS (
          SELECT *, ntile(5) OVER (ORDER BY last_seen, id) AS r,
                 ntile(5) OVER (ORDER BY frequency, id) AS f,
                 ntile(5) OVER (ORDER BY monetary, id) AS m FROM c)
        SELECT CASE WHEN r >= 4 AND f >= 4 THEN 'Champions'
                    WHEN r >= 3 AND f >= 3 THEN 'Loyal'
                    WHEN r >= 4 THEN 'Recent'
                    WHEN r <= 2 AND (f >= 4 OR m >= 4) THEN 'At risk'
                    WHEN r <= 2 THEN 'Dormant'
                    ELSE 'Needs attention' END AS segment,
               count(*) AS customers, round(sum(monetary), 2) AS revenue,
               round(avg(monetary), 2) AS avg_customer_value,
               round(avg(frequency), 1) AS avg_visits
        FROM s GROUP BY 1 ORDER BY revenue DESC""")
    if segments.empty:
        raise InvalidRequestError("No customer data found")
    total = segments["revenue"].sum()
    top = segments.iloc[0]
    summary = [
        f"{int(segments['customers'].sum()):,} customers analysed.",
        f"{top['segment']} bring the most revenue ({top['revenue'] / total * 100:.0f}%).",
        "Scores are relative fifths within this data, not fixed thresholds.",
    ]
    return result(
        summary,
        chart("Revenue by customer segment", "bar", segments, "segment", ["revenue"]),
        table("Customer segments", segments),
    )


@analysis(
    title="Cohort retention", category="Customers", dataset="sales_lines",
    description="Share of each month's new customers who come back in later months.",
    params=(CUSTOMER, DATE),
    example={"customer_column": "customer_id", "date_column": "date"},
)
def cohorts(db: Warehouse, customer_column: str, date_column: str) -> dict:
    customer, date = db.column(customer_column), db.column(date_column, "date")
    rows = db.fetch(f"""
        WITH a AS (SELECT DISTINCT {customer} AS id, date_trunc('month', {date}) AS month
                   FROM data WHERE {customer} IS NOT NULL AND {date} IS NOT NULL),
        f AS (SELECT id, min(month) AS cohort FROM a GROUP BY 1)
        SELECT strftime(cohort, '%Y-%m') AS cohort,
               date_diff('month', cohort, month) AS offset_month, count(*) AS active
        FROM a JOIN f USING (id) GROUP BY 1, 2 ORDER BY 1, 2""")
    if rows.empty:
        raise InvalidRequestError("No customer data found")
    pivot = rows.pivot(index="cohort", columns="offset_month", values="active")
    sizes = pivot[0]
    retention = (pivot.div(sizes, axis=0) * 100).round(1).iloc[:14, :13]
    # Months that happened with nobody active are 0%; future months stay empty.
    last = max(pd.Period(r.cohort, "M") + int(r.offset_month) for r in rows.itertuples())
    for cohort in retention.index:
        for offset in retention.columns:
            if pd.isna(retention.loc[cohort, offset]) and pd.Period(cohort, "M") + offset <= last:
                retention.loc[cohort, offset] = 0.0
    shown = retention.rename(columns=lambda c: f"month_{c}")
    shown.insert(0, "customers", sizes.reindex(shown.index).astype(int))
    summary = [f"{len(pivot)} monthly cohorts (the first {len(retention)} shown)."]
    if 1 in retention.columns and retention[1].notna().any():
        summary.append(f"Average next-month retention: {retention[1].mean():.1f}%.")
    summary.append("The first cohort holds everyone who was already shopping when data starts.")
    summary.append("The last month of data may be incomplete, which lowers its figures.")
    return result(
        summary,
        heatmap("Retention % by first month", retention),
        table("Cohort retention %", shown.reset_index()),
    )


@analysis(
    title="Pareto / ABC analysis", category="Products", dataset="sales_lines",
    description="Which items make up 80% of value (A), the next 15% (B) and the rest (C).",
    params=(ITEM, VALUE),
    example={"item_column": "product", "value_column": "revenue"},
)
def pareto(db: Warehouse, item_column: str, value_column: str) -> dict:
    item, value = db.column(item_column), db.column(value_column, "number")
    frame = db.fetch(f"""
        WITH g AS (SELECT CAST({item} AS VARCHAR) AS item, sum({value})::DOUBLE AS total
                   FROM data GROUP BY 1 HAVING sum({value}) > 0),
        c AS (SELECT *, sum(total) OVER (ORDER BY total DESC, item) / sum(total) OVER () * 100
                     AS cumulative,
                     total / sum(total) OVER () * 100 AS share FROM g)
        SELECT item, round(total, 2) AS total, round(cumulative, 2) AS cumulative_pct,
               CASE WHEN cumulative - share < 80 THEN 'A'
                    WHEN cumulative - share < 95 THEN 'B' ELSE 'C' END AS class
        FROM c ORDER BY c.total DESC, item""")
    if frame.empty:
        raise InvalidRequestError("No positive values to rank")
    a = int((frame["class"] == "A").sum())
    summary = [
        f"{a} of {len(frame):,} items are class A (about 80% of value).",
        f"Top item: {frame['item'][0]}.",
    ]
    return result(
        summary,
        chart("Top items by value", "bar", frame.head(20), "item", ["total"]),
        table("ABC classification", frame.head(500)),
    )


@analysis(
    title="Market basket analysis", category="Products", dataset="sales_lines",
    description="Products bought together on one visit: support, confidence and lift.",
    params=(Param("basket_column", "Basket", hint="basket|order|invoice|receipt"), ITEM),
    example={"basket_column": "basket_id", "item_column": "product"},
)
def basket(db: Warehouse, basket_column: str, item_column: str) -> dict:
    order, item = db.column(basket_column), db.column(item_column)
    if basket_column == item_column:
        raise InvalidRequestError("Basket and item must be different columns")
    # The 100 most common items keep the self-join bounded.
    frame = db.fetch(f"""
        WITH top AS (SELECT {item} AS i FROM data WHERE {item} IS NOT NULL
                     GROUP BY 1 ORDER BY count(*) DESC LIMIT 100),
        b AS (SELECT DISTINCT {order} AS o, CAST({item} AS VARCHAR) AS i FROM data
              WHERE {order} IS NOT NULL
                AND CAST({item} AS VARCHAR) IN (SELECT CAST(i AS VARCHAR) FROM top)),
        n AS (SELECT count(DISTINCT o) AS total FROM b),
        s AS (SELECT i, count(*) AS c FROM b GROUP BY 1),
        p AS (SELECT x.i AS a, y.i AS b, count(*) AS together
              FROM b x JOIN b y ON x.o = y.o AND x.i <> y.i GROUP BY 1, 2)
        SELECT a AS if_bought, b AS also_bought, together,
               round(together * 100.0 / total, 3) AS support_pct,
               round(together * 100.0 / sa.c, 2) AS confidence_pct,
               round(together * total * 1.0 / (sa.c * sb.c), 3) AS lift
        FROM p JOIN s sa ON sa.i = a JOIN s sb ON sb.i = b, n
        WHERE together >= 20 ORDER BY lift DESC, together DESC, a LIMIT 100""")
    if frame.empty:
        raise InvalidRequestError("No two items appear together often enough")
    best = frame.iloc[0]
    summary = [
        f"Strongest link: {best['if_bought']} → {best['also_bought']} (lift {best['lift']}).",
        "Lift near 1 means no real association.",
    ]
    return result(summary, table("Product associations", frame))


def _daily(db: Warehouse, date_column: str, value_column: str) -> pd.Series:
    date, value = db.column(date_column, "date"), db.column(value_column, "number")
    frame = db.fetch(
        f"SELECT CAST(date_trunc('day', {date}) AS TIMESTAMP) AS d, sum({value})::DOUBLE AS v "
        f"FROM data WHERE {date} IS NOT NULL AND {value} IS NOT NULL GROUP BY 1 ORDER BY 1"
    )
    return frame.set_index(pd.to_datetime(frame["d"]))["v"]


@analysis(
    title="Anomaly detection", category="Monitoring", dataset="sales_lines",
    description="Days that differ sharply from the same weekday in the surrounding weeks.",
    params=(DATE, VALUE,
            Param("sensitivity", "Sensitivity (lower finds more)", type="number", default=3.5)),
    example=LINES,
)
def anomalies(db: Warehouse, date_column: str, value_column: str,
              sensitivity: float = 3.5) -> dict:
    series = _daily(db, date_column, value_column)
    if len(series) < 42:
        raise InvalidRequestError("Need at least six weeks of daily data")
    series = series.asfreq("D", fill_value=0)
    # Compare each day with the same weekday three weeks either side.
    expected = series.groupby(series.index.dayofweek).transform(
        lambda s: s.rolling(7, center=True, min_periods=3).median()
    )
    residual = series - expected
    scale = float((residual - residual.median()).abs().median()) * 1.4826
    if not scale:
        raise InvalidRequestError("The series varies too little to judge")
    score = residual / scale
    found = pd.DataFrame({
        "date": series.index.strftime("%Y-%m-%d"), "value": series.round(2).to_numpy(),
        "expected": expected.round(2).to_numpy(), "score": score.round(2).to_numpy(),
    })
    found = found[found["score"].abs() > max(sensitivity, 1)]
    found = found.sort_values("score", key=abs, ascending=False).head(50)
    line = pd.DataFrame({"date": series.index.strftime("%Y-%m-%d"),
                         "value": series.round(2).to_numpy(),
                         "expected": expected.round(2).to_numpy()})
    return result(
        [f"{len(found)} unusual day(s) found.",
         "Holidays and promotions are not modelled, so check them before acting."],
        chart("Daily values", "line", line, "date", ["value", "expected"]),
        table("Unusual days", found.reset_index(drop=True)),
    )


@analysis(
    title="Pivot table", category="Reporting", dataset="sales_lines",
    description="Cross-tabulate a measure by two dimensions.",
    params=(
        Param("row_column", "Rows", hint="branch|city|region"),
        Param("column_column", "Columns", hint="category|tier"),
        VALUE,
        Param("aggregate", "Aggregate", type="choice", default="sum",
              choices=("sum", "avg", "count", "min", "max")),
    ),
    example={"row_column": "branch", "column_column": "category", "value_column": "revenue",
             "aggregate": "sum"},
)
def pivot(db: Warehouse, row_column: str, column_column: str, value_column: str,
          aggregate: str = "sum") -> dict:
    row, column = db.column(row_column), db.column(column_column)
    value = db.column(value_column, "number")
    if row_column == column_column:
        raise InvalidRequestError("Choose two different dimensions")
    sizes = db.fetch(
        f"SELECT count(DISTINCT {row}) AS r, count(DISTINCT {column}) AS c FROM data"
    ).iloc[0]
    if sizes["r"] > 200 or sizes["c"] > 30:
        raise InvalidRequestError("Too many categories (limit 200 rows by 30 columns)")
    long = db.fetch(
        f"SELECT CAST({row} AS VARCHAR) AS r, CAST({column} AS VARCHAR) AS c, "
        f"{aggregate}({value})::DOUBLE AS v FROM data GROUP BY 1, 2"
    )
    wide = long.fillna({"r": "(missing)", "c": "(missing)"}).pivot(
        index="r", columns="c", values="v"
    ).round(2)
    title = f"{aggregate} of {value_column}: {row_column} by {column_column}"
    label = row_column if row_column not in wide.columns else f"{row_column} (row)"
    return result(
        [title + "."], heatmap(title, wide),
        table(title, wide.rename_axis(label).reset_index()),
    )


@analysis(
    title="What-if scenario", category="Planning", dataset="sales_lines",
    description="Effect of price, volume and unit-cost changes on revenue and margin.",
    params=(
        Param("revenue_column", "Revenue", kind="number", hint="revenue|sales|amount"),
        Param("cost_column", "Cost", kind="number", hint="cost"),
        Param("price_change_pct", "Price change %", type="number", default=3),
        Param("volume_change_pct", "Volume change %", type="number", default=-2),
        Param("cost_change_pct", "Unit cost change %", type="number", default=0),
    ),
    example={"revenue_column": "revenue", "cost_column": "cost", "price_change_pct": 3,
             "volume_change_pct": -2, "cost_change_pct": 0},
)
def what_if(db: Warehouse, revenue_column: str, cost_column: str, price_change_pct: float = 0,
            volume_change_pct: float = 0, cost_change_pct: float = 0) -> dict:
    revenue, cost = db.column(revenue_column, "number"), db.column(cost_column, "number")
    if min(price_change_pct, volume_change_pct, cost_change_pct) < -100:
        raise InvalidRequestError("A change cannot be below -100%")
    base = db.fetch(
        f"SELECT coalesce(sum({revenue}), 0)::DOUBLE AS r, "
        f"coalesce(sum({cost}), 0)::DOUBLE AS c FROM data"
    ).iloc[0]
    volume = 1 + volume_change_pct / 100
    new_revenue = base["r"] * (1 + price_change_pct / 100) * volume
    new_cost = base["c"] * (1 + cost_change_pct / 100) * volume
    frame = pd.DataFrame({
        "measure": ["Revenue", "Cost", "Gross margin"],
        "current": [base["r"], base["c"], base["r"] - base["c"]],
        "scenario": [new_revenue, new_cost, new_revenue - new_cost],
    }).round(2)
    frame["change"] = (frame["scenario"] - frame["current"]).round(2)
    return result(
        [f"Gross margin changes by {frame['change'][2]:+,.0f}.",
         "This is arithmetic on your assumptions; it does not estimate how shoppers react. "
         "Use the price elasticity analysis for that."],
        chart("Current against scenario", "bar", frame, "measure", ["current", "scenario"]),
        table("Scenario", frame),
    )
