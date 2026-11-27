"""Descriptive and inferential statistics."""

import numpy as np
import pandas as pd
from scipy import stats

from grocery.features.lab.domain.registry import Param, analysis
from grocery.features.lab.infrastructure.suite.sampling import MAX_LEVELS, load
from grocery.features.warehouse.infrastructure.duck import Warehouse
from grocery.shared.artifacts import chart, heatmap, result, table
from grocery.shared.errors import InvalidRequestError


def _verdict(p_value: float) -> str:
    if p_value < 0.05:
        return "statistically significant at the 5% level"
    return "not statistically significant at the 5% level"


@analysis(
    title="Descriptive statistics", category="Statistics", dataset="baskets",
    description="Centre, spread and shape of one numeric column, with a histogram.",
    params=(Param("value_column", "Column", kind="number", hint="revenue|spend|amount"),),
    example={"value_column": "revenue"},
)
def descriptive(db: Warehouse, value_column: str) -> dict:
    db.column(value_column, "number")
    frame, notes = load(db, [value_column], limit=200_000)
    values = frame[value_column].astype(float)
    measures = {
        "count": len(values), "mean": values.mean(), "median": values.median(),
        "std deviation": values.std(), "min": values.min(),
        "25th percentile": values.quantile(0.25), "75th percentile": values.quantile(0.75),
        "max": values.max(), "skewness": values.skew(), "excess kurtosis": values.kurt(),
    }
    counts, edges = np.histogram(values, bins=30)
    bins = pd.DataFrame({"from": [f"{v:,.4g}" for v in edges[:-1]], "rows": counts})
    skew = measures["skewness"]
    shape = "right-skewed" if skew > 0.5 else "left-skewed" if skew < -0.5 else "fairly symmetric"
    summary = pd.DataFrame(
        {"measure": list(measures), "value": [round(float(v), 4) for v in measures.values()]}
    )
    return result(
        [f"Mean {values.mean():,.2f}, median {values.median():,.2f}; the data is {shape}.", *notes],
        chart(f"Distribution of {value_column}", "bar", bins, "from", ["rows"]),
        table("Summary statistics", summary),
    )


@analysis(
    title="Correlation matrix", category="Statistics", dataset="customers",
    description="Pearson correlation between numeric columns.",
    params=(Param("columns", "Numeric columns", type="columns", kind="number"),),
    example={"columns": ["visits_per_week", "avg_basket_value", "total_spend", "promo_share",
                         "premium_share", "distinct_products"]},
)
def correlation_matrix(db: Warehouse, columns: list[str]) -> dict:
    for name in columns:
        db.column(name, "number")
    if len(columns) < 2:
        raise InvalidRequestError("Choose at least two columns")
    frame, notes = load(db, columns, limit=100_000)
    matrix = frame.astype(float).corr().round(3)
    pairs = matrix.where(np.triu(np.ones(matrix.shape), k=1).astype(bool)).stack().dropna()
    if pairs.empty:
        raise InvalidRequestError("The columns vary too little to correlate")
    a, b = pairs.abs().idxmax()
    return result(
        [f"Strongest pair: {a} and {b} (r = {pairs[(a, b)]:.2f}).",
         "Correlation does not show cause.", *notes],
        heatmap("Correlation matrix", matrix),
        table("Correlations", matrix.rename_axis("column").reset_index()),
    )


@analysis(
    title="Compare groups (t-test / ANOVA)", category="Statistics", dataset="customers",
    description="Does the average of a measure differ between groups?",
    params=(Param("group_column", "Group", hint="segment|catchment|lapsed|weekday"),
            Param("value_column", "Measure", kind="number", hint="spend|revenue|basket")),
    example={"group_column": "catchment", "value_column": "avg_basket_value"},
)
def group_comparison(db: Warehouse, group_column: str, value_column: str) -> dict:
    db.column(value_column, "number")
    if group_column == value_column:
        raise InvalidRequestError("Choose two different columns")
    frame, notes = load(db, [group_column, value_column], limit=100_000)
    groups = {
        str(name): g[value_column].astype(float).to_numpy()
        for name, g in frame.groupby(group_column) if len(g) >= 2
    }
    if not 2 <= len(groups) <= MAX_LEVELS:
        raise InvalidRequestError(f"Need between 2 and {MAX_LEVELS} groups with 2+ rows each")
    samples = list(groups.values())
    if all(np.ptp(s) == 0 for s in samples):
        raise InvalidRequestError("The measure does not vary within any group")
    if len(samples) == 2:
        a, b = samples
        test, robust = stats.ttest_ind(a, b, equal_var=False), stats.mannwhitneyu(a, b)
        pooled = np.sqrt((a.var(ddof=1) + b.var(ddof=1)) / 2)
        effect = ("Cohen's d", float((a.mean() - b.mean()) / pooled) if pooled else 0.0)
        names = ("Welch t-test", "Mann-Whitney U")
    else:
        test, robust = stats.f_oneway(*samples), stats.kruskal(*samples)
        everything = np.concatenate(samples)
        between = sum(len(s) * (s.mean() - everything.mean()) ** 2 for s in samples)
        effect = ("eta squared", float(between / ((everything - everything.mean()) ** 2).sum()))
        names = ("One-way ANOVA", "Kruskal-Wallis")
    summary = pd.DataFrame([
        {"group": n, "rows": len(s), "mean": s.mean(), "median": np.median(s),
         "std": s.std(ddof=1)}
        for n, s in groups.items()
    ]).round(4)
    tests = pd.DataFrame([
        {"test": names[0], "statistic": float(test.statistic), "p_value": float(test.pvalue)},
        {"test": names[1], "statistic": float(robust.statistic), "p_value": float(robust.pvalue)},
    ])
    return result(
        [f"The difference in means is {_verdict(test.pvalue)} (p = {test.pvalue:.4g}).",
         f"Effect size ({effect[0]}): {effect[1]:.3f}. Judge importance by this, not by p.",
         *notes],
        chart(f"Average {value_column} by {group_column}", "bar", summary, "group", ["mean"]),
        table("Groups", summary),
        table("Tests", tests),
    )


@analysis(
    title="Association test (chi-square)", category="Statistics", dataset="customers",
    description="Are two categorical columns related?",
    params=(Param("first_column", "First category", hint="segment|catchment|weekday"),
            Param("second_column", "Second category", hint="lapsed|catchment|tier")),
    example={"first_column": "catchment", "second_column": "segment"},
)
def association_test(db: Warehouse, first_column: str, second_column: str) -> dict:
    if first_column == second_column:
        raise InvalidRequestError("Choose two different columns")
    frame, notes = load(db, [first_column, second_column], limit=100_000)
    if max(frame[first_column].nunique(), frame[second_column].nunique()) > MAX_LEVELS:
        raise InvalidRequestError(f"Each column may have at most {MAX_LEVELS} different values")
    observed = pd.crosstab(frame[first_column].astype(str), frame[second_column].astype(str))
    if min(observed.shape) < 2:
        raise InvalidRequestError("Each column needs at least two different values")
    chi2, p_value, dof, expected = stats.chi2_contingency(observed)
    v = float(np.sqrt(chi2 / (observed.to_numpy().sum() * (min(observed.shape) - 1))))
    summary = [
        f"The association is {_verdict(p_value)} (chi-square {chi2:.2f}, dof {dof}, "
        f"p = {p_value:.4g}).",
        f"Strength (Cramér's V): {v:.3f}, from 0 (none) to 1.", *notes,
    ]
    if (expected < 5).any():
        summary.append("Some expected counts are below 5, so the test is unreliable.")
    shares = (observed.div(observed.sum(axis=1), axis=0) * 100).round(2)
    counts = observed.rename_axis(index="group", columns=None).reset_index()
    return result(
        summary,
        heatmap(f"{second_column} share within each {first_column} (%)", shares),
        table("Observed counts", counts),
    )
