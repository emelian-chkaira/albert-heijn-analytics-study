"""A rule-based planner, so the analyst works (and is testable) without an API key.

It recognises the common question shapes only. It is not a language model.
"""

import json
import re

from grocery.features.analyst.domain.conversation import ToolCall, Turn

MEASURES = (
    (r"margin (%|percent|rate)|margin pct", "margin_pct"),
    (r"margin|profit", "margin"),
    (r"basket value|spend per (visit|basket)", "basket_value"),
    (r"active customers|how many customers", "active_customers"),
    (r"promotion share|promo share", "promo_share"),
    (r"units|volume", "units"),
    (r"baskets|visits|transactions", "baskets"),
)
ADDITIVE = ("revenue", "margin", "units", "baskets")
DIMENSIONS = ("category", "branch", "city", "catchment", "tier", "brand", "product")

ANALYSIS_RULES = (
    (r"elasticit|price sensitiv", "price_elasticity"),
    (r"churn|lapse|stop(ped)? (coming|shopping)|classif", "classification"),
    (r"promotion|promo\b|bonus|discount", "promotion_effect"),
    (r"bought together|market basket|association", "basket"),
    (r"abc|xyz|inventory class|assortment", "abc_xyz"),
    (r"pareto|80/20|80-20", "pareto"),
    (r"rfm|best customers|customer segment", "rfm"),
    (r"cohort|retention", "cohorts"),
    (r"cluster", "clustering"),
    (r"regression|what explains|drives spend", "linear_regression"),
    (r"correlat", "correlation_matrix"),
    (r"anomal|unusual|outlier", "anomalies"),
    (r"decompos|seasonal|trend", "decomposition"),
    (r"what[- ]if|scenario", "what_if"),
    (r"t-test|anova|differ between", "group_comparison"),
    (r"chi[- ]?square", "association_test"),
    (r"distribution|descriptive", "descriptive"),
)


def _first(rules, text: str, default=None):
    return next((value for pattern, value in rules if re.search(pattern, text)), default)


def plan(question: str) -> tuple[str, dict]:
    q = question.lower()
    measure = _first(MEASURES, q, "revenue")
    split = next((d for d in DIMENSIONS if re.search(rf"\b{d}(es|ies|s)?\b", q)), None)
    if "categories" in q:
        split = "category"

    if re.search(r"quarter|qoq|yoy|year[- ]over[- ]year", q):
        args = {"measure": measure}
        if split in ("category", "branch", "catchment", "tier"):
            args["split"] = split
        return "quarterly_review", args
    if re.search(r"forecast|next (week|month|year)|expect|predict (revenue|sales|margin)", q):
        grain = "month" if "month" in q else "week"
        return "forecast_measure", {
            "measure": measure if measure in ADDITIVE else "revenue", "grain": grain
        }
    if key := _first(ANALYSIS_RULES, q):
        return key, {}
    if re.search(r"kpi|target|how are we doing|overview", q):
        return "kpi_status", {}
    if re.search(r"why|decreas|drop|declin|increas|grow|chang", q):
        return "explain_change", {
            "measure": measure, "split": split or "category",
            "period": "quarter" if "quarter" in q else "month",
        }
    if split:
        column = {"revenue": "sum(revenue)", "margin": "sum(margin)", "units": "sum(quantity)",
                  "baskets": "count(DISTINCT basket_id)"}.get(measure, "sum(revenue)")
        name = measure if measure in ADDITIVE else "revenue"
        return "create_chart", {
            "query": f"SELECT {split}, round({column}, 2) AS {name} FROM sales_lines "
                     "GROUP BY 1 ORDER BY 2 DESC LIMIT 15",
            "title": f"{name.title()} by {split}", "chart_type": "bar", "x": split, "y": name,
        }
    return "describe_data", {}


def summarise(name: str, payload: str, is_error: bool) -> str:
    if is_error:
        return f"I could not complete that analysis: {payload}"
    try:
        data = json.loads(payload)
    except json.JSONDecodeError:
        return "The analysis ran; the results are below."
    if isinstance(data, dict) and "summary" in data:
        return "\n".join(f"- {line}" for line in data["summary"])
    if name == "quarterly_review":
        full = [r for r in data["quarters"] if r["complete"]]
        last = full[-1]
        lines = [f"Latest complete quarter **{last['quarter']}**: {last['value']:,.1f} "
                 f"({data['label'].lower()})."]
        for key, text in (("qoq_pct", "the quarter before"), ("yoy_pct", "a year earlier")):
            if last[key] is not None:
                lines.append(f"- {last[key]:+.1f}% against {text}")
        for p in data["projection"]:
            lines.append(f"- Expected {p['quarter']}: {p['expected']:,.0f} "
                         f"(range {p['low']:,.0f} to {p['high']:,.0f})")
        return "\n".join(lines)
    if name == "forecast_measure":
        error = data["accuracy"]["wape_pct"]
        lines = [f"Best model: **{data['model'].replace('_', ' ')}** (backtest error "
                 f"{error:.1f}%).", ""]
        lines += [f"- {f['period']}: {f['value']:,.0f} (80% range {f['low_80']:,.0f} to "
                  f"{f['high_80']:,.0f})" for f in data["forecast"][:8]]
        return "\n".join(lines)
    if name == "explain_change":
        change = data["change_pct"]
        lines = [f"{data['measure']} went from {data['previous']:,.1f} "
                 f"({data['previous_period']}) to {data['current']:,.1f} "
                 f"({data['current_period']})"
                 + (f", {change:+.1f}%." if change is not None else "."), "", "Largest moves:"]
        lines += [f"- {d[data['split']]}: {d['change']:+,.1f}" for d in data["drivers"][:3]]
        return "\n".join(lines)
    return "Here are the results."


class OfflinePlanner:
    def next_turn(self, system: str, messages: list[dict], tools: list[dict]) -> Turn:
        last = messages[-1]["content"]
        if isinstance(last, str):
            name, args = plan(last)
            call = ToolCall("offline-1", name, args)
            block = {"type": "tool_use", "id": call.id, "name": name, "input": args}
            return Turn([block], "", [call])
        name = messages[-2]["content"][0]["name"]
        text = summarise(name, last[0]["content"], last[0]["is_error"])
        return Turn([{"type": "text", "text": text}], text, [])
