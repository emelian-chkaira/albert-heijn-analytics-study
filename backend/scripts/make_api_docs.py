"""Generate docs/api-reference.md from the API itself.

The endpoint list, parameters and response models come from the app's own OpenAPI schema,
and every example response is a real answer from the app run in-process against the local
database (shortened). So the document cannot drift from the code: regenerate it after
changing an endpoint.

    uv run python scripts/make_api_docs.py

Needs the pipeline to have run (backend/data/grocery.db) and the document index to exist
(python -m grocery.pipeline.index_docs); otherwise some examples show a 503.
"""

import json
import urllib.parse
from pathlib import Path

from fastapi.testclient import TestClient

from grocery.api.app import app

CLIENT = TestClient(app)
OUT = Path(__file__).resolve().parents[2] / "docs" / "api-reference.md"

# What to call for each endpoint's example: path values, query values, JSON body.
EXAMPLES: dict[tuple[str, str], dict] = {
    ("GET", "/api/assistant/search"): {"query": {"q": "how is the forecast error measured", "k": 2}},
    ("GET", "/api/branches/{store_id}"): {"path": {"store_id": 6}},
    ("GET", "/api/flyer/orders"): {"query": {"store_id": 1}},
    ("GET", "/api/dataset/{table}"): {"path": {"table": "stores"}, "query": {"size": 2}},
    ("GET", "/api/forecast/series"): {"query": {"store_id": 1, "product_id": 8}},
    ("GET", "/api/forecast/risks"): {"query": {"store_id": 1, "status": "stockout_risk"}},
    ("POST", "/api/forecast/what-if"): {"body": {"store_id": 1, "product_id": 8, "discount": 0.2}},
    ("GET", "/api/segments/scatter"): {"query": {"limit": 100}},
    ("GET", "/api/customers"): {"query": {"segment_id": 1, "limit": 2}},
    ("GET", "/api/customers/{customer_id}"): {"path": {"customer_id": 17}},
    ("GET", "/api/data/datasets/{key}/rows"): {"path": {"key": "baskets"}, "query": {"size": 2}},
    ("GET", "/api/data/datasets/{key}/profile"): {"path": {"key": "baskets"}},
    ("POST", "/api/data/query"): {"body": {"sql": "SELECT category, round(sum(revenue)) AS revenue FROM data "
                                                  "GROUP BY 1 ORDER BY 2 DESC LIMIT 3", "dataset": "sales_lines"}},
    ("POST", "/api/planner/plan"): {"body": {"weeks": 1, "size": 4}},
    ("POST", "/api/experiments/size"): {"body": {"baseline": 0.1, "lift": 0.2}},
    ("POST", "/api/experiments/simulate"): {"body": {"per_group": 1000, "looks": 10}},
    ("GET", "/api/outlook/forecast"): {"query": {"metric": "revenue", "grain": "week", "horizon": 4}},
    ("GET", "/api/outlook/quarters"): {"query": {"metric": "revenue"}},
    ("POST", "/api/lab/analyses/{key}"): {"path": {"key": "pareto"},
                                          "body": {"dataset": "sales_lines",
                                                   "inputs": {"item_column": "product", "value_column": "revenue"}}},
}
TAG_ORDER = ["overview", "catalog", "branches", "flyer", "flyer planner", "experiments", "forecast", "segments",
             "customers", "offers", "dataset", "assistant", "data explorer", "outlook",
             "analytics lab", "kpis and dashboard", "analyst", "briefing"]
TAG_BLURB = {
    "overview": "Health check and the headline numbers of the home page.",
    "catalog": "Stores, products and the date range of the data.",
    "branches": "Analysis of each Albert Heijn branch against the network.",
    "flyer": "The suggested weekly flyer and branch order quantities.",
    "flyer planner": "Draft the flyers of the coming weeks, review past promotions, keep plans.",
    "experiments": "Size and simulate A/B tests, from the shares seen in the receipts.",
    "forecast": "Demand forecasts, stock risks, backtest results and the promotion what-if.",
    "segments": "Customer segments found by clustering.",
    "customers": "Customers with their personal offers and flyer order.",
    "offers": "Offer counts and the offline ranking test.",
    "dataset": "Browse every database table, labelled real, simulated or model output.",
    "assistant": "Search the project documentation by meaning (embeddings).",
    "data explorer": "Analysis datasets: rows, profile, read-only SQL, export and upload.",
    "outlook": "Backtested forecasts and the quarterly review.",
    "analytics lab": "Statistical, predictive and business analyses.",
    "kpis and dashboard": "Targets and pinned results.",
    "analyst": "Questions in plain language, answered with tools.",
    "briefing": "A PDF report.",
}


def call(method: str, path: str, query=None, body=None):
    response = CLIENT.request(method, path, params=query, json=body)
    return response.status_code, response.json()


def shorten(value, depth=0):
    """Make a real response readable: 2 list items, 8 keys, 3 decimals, short strings."""
    if isinstance(value, float):
        return round(value, 3)
    if isinstance(value, str):
        return value if len(value) <= 110 else value[:107] + "..."
    if isinstance(value, list):
        out = [shorten(v, depth + 1) for v in value[:2]]
        return out + [f"... {len(value) - 2} more"] if len(value) > 2 else out
    if isinstance(value, dict):
        items = list(value.items())
        out = {k: shorten(v, depth + 1) for k, v in items[:8]}
        if len(items) > 8:
            out["..."] = f"{len(items) - 8} more keys"
        return out
    return value


def _pattern(regex: str) -> str:
    """'^(a|b|c)$' becomes 'one of a, b, c' (a pipe would also break a markdown table)."""
    inner = regex.removeprefix("^(").removesuffix(")$")
    return "one of " + ", ".join(inner.split("|")) if inner != regex else f"pattern {regex}"


def type_of(schema: dict) -> str:
    if "$ref" in schema:
        return f"[{schema['$ref'].split('/')[-1]}](#{schema['$ref'].split('/')[-1].lower()})"
    for key in ("anyOf", "oneOf"):
        if key in schema:
            parts = [type_of(s) for s in schema[key]]
            return " or ".join(p for p in parts if p != "null") + (" or null" if "null" in parts else "")
    kind = schema.get("type", "any")
    if kind == "array":
        return f"list of {type_of(schema.get('items', {}))}"
    if kind == "object" and "additionalProperties" in schema:
        extra = schema["additionalProperties"]
        return f"object of {type_of(extra) if isinstance(extra, dict) else 'any'}"
    if "contentMediaType" in schema:
        return "file"
    if "enum" in schema:
        return " / ".join(f"`{v}`" for v in schema["enum"])
    return kind


def main() -> None:
    _, spec = call("GET", "/openapi.json")
    schemas = spec["components"]["schemas"]
    ops = [(m.upper(), p, o) for p, item in spec["paths"].items() for m, o in item.items()]
    ops.sort(key=lambda x: (TAG_ORDER.index(x[2]["tags"][0]) if x[2]["tags"][0] in TAG_ORDER else 99,
                            x[1], x[0]))

    lines = [
        "# API reference",
        "",
        "> Generated by `backend/scripts/make_api_docs.py` from the app's OpenAPI schema; the "
        "example responses are real answers from the app run against the local database, shortened. "
        "Do not edit by hand: regenerate after changing an endpoint "
        "(`cd backend && PYTHONPATH=. uv run python scripts/make_api_docs.py`).",
        "",
        "## Basics",
        "",
        "| | |",
        "|---|---|",
        "| Base URL (local) | `http://localhost:8000` (direct) or `http://localhost:8080` (through the web app's nginx; "
        "both serve `/api/...`) |",
        "| Interactive docs | `GET /docs` (Swagger UI) and `GET /openapi.json` |",
        "| Format | JSON, except the CSV export, the PDF briefing and the file upload. Dates are ISO 8601 (`2026-11-09`). Money is in euros as a number. |",
        "| Authentication | **None.** This is a local study project; do not expose it to the internet as is. |",
        "| Methods | `GET` only reads. `POST` computes, except `/api/data/upload`, `/api/kpis` and `/api/pins`, which save. "
        "`DELETE` removes uploads, targets and pins. |",
        "| CORS | Browsers on the origins listed in the `CORS_ORIGINS` setting may call it. |",
        "| Data | Stores and products are real open data; shoppers, receipts and stock are simulated "
        "(see the `Dataset` endpoints and the README). |",
        "",
        "### Errors",
        "",
        "All errors are JSON.",
        "",
        "| Status | When | Body |",
        "|---|---|---|",
        '| `400` | A request that makes no sense, for example SQL that is not one SELECT | `{"detail": "..."}` |',
        '| `404` | An id or table name does not exist | `{"detail": "Unknown table: users"}` |',
        '| `422` | A parameter has the wrong type or is out of range | `{"detail": [{"loc": [...], "msg": "...", "type": "..."}]}` |',
        '| `503` | The pipeline or the document index has not produced data yet | `{"detail": "..."}` |',
        "",
        "## Endpoints",
        "",
        "| Method | Path | Purpose |",
        "|---|---|---|",
    ]
    for method, path, op in ops:
        # GitHub's heading anchor: lower case, spaces to hyphens, slashes/braces dropped.
        anchor = f"{method.lower()}-{path}".replace("/", "").replace("{", "").replace("}", "")
        purpose = (op.get("description") or op.get("summary", "")).strip().split("\n")[0]
        lines.append(f"| `{method}` | [`{path}`](#{anchor}) | {purpose} |")

    current_tag = None
    for method, path, op in ops:
        tag = op["tags"][0]
        if tag != current_tag:
            current_tag = tag
            lines += ["", f"## {tag.capitalize()}", "", TAG_BLURB.get(tag, ""), ""]
        lines += [f"### `{method} {path}`", ""]
        if op.get("description"):
            lines += [op["description"].strip(), ""]

        params = op.get("parameters", [])
        if params:
            lines += ["| Parameter | In | Type | Required | Default | Notes |", "|---|---|---|---|---|---|"]
            for p in params:
                s = p["schema"]
                notes = p.get("description", "")
                limits = ", ".join(
                    _pattern(s[k]) if k == "pattern" else f"{k} {s[k]}"
                    for k in ("minimum", "maximum", "minLength", "maxLength", "pattern")
                    if k in s
                )
                if "anyOf" in s:   # optional parameter: look for a pattern inside the union
                    limits = ", ".join(_pattern(a["pattern"]) for a in s["anyOf"] if "pattern" in a)
                if limits:
                    notes = f"{notes} ({limits})".strip()
                default = "" if "default" not in s else f"`{s['default']}`"
                lines.append(f"| `{p['name']}` | {p['in']} | {type_of(s)} | {'yes' if p.get('required') else 'no'} "
                             f"| {default} | {notes} |")
            lines.append("")
        body = op.get("requestBody")
        if body:
            kind, media = next(iter(body["content"].items()))
            lines += [f"**Request body** (`{kind}`): {type_of(media['schema'])}", ""]
        responses = op["responses"]
        done = next(responses[c] for c in ("200", "201", "204") if c in responses)
        ok = done.get("content", {}).get("application/json", {}).get("schema")
        if ok:
            lines += [f"**Returns**: {type_of(ok)}", ""]

        # Only call what cannot change anything, and only what answers with JSON.
        example = EXAMPLES.get((method, path))
        if path in ("/api/briefing.pdf", "/api/data/export") or (method != "GET" and example is None):
            continue
        example = example or {}
        real_path = path
        for name, value in example.get("path", {}).items():
            real_path = real_path.replace("{" + name + "}", str(value))
        status, answer = call(method, real_path, example.get("query"), example.get("body"))
        curl = f"curl -s{' -X POST' if method == 'POST' else ''} 'http://localhost:8000{real_path}"
        if example.get("query"):
            curl += "?" + urllib.parse.urlencode(example["query"])
        curl += "'"
        if example.get("body"):
            curl += f" \\\n  -H 'Content-Type: application/json' -d '{json.dumps(example['body'])}'"
        lines += ["```bash", curl, "```", "", f"Response `{status}` (shortened):", "",
                  "```json", json.dumps(shorten(answer), indent=2, ensure_ascii=False), "```", ""]

    lines += ["## Models", "", "Field types of the response and request bodies above.", ""]
    for name in sorted(schemas):
        if name in ("HTTPValidationError", "ValidationError"):
            continue
        schema = schemas[name]
        lines += [f"### {name}", ""]
        props = schema.get("properties", {})
        required = set(schema.get("required", []))
        lines += ["| Field | Type | Required |", "|---|---|---|"]
        for field, fs in props.items():
            lines.append(f"| `{field}` | {type_of(fs)} | {'yes' if field in required else 'no'} |")
        lines.append("")

    OUT.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")
    print(f"Wrote {OUT} ({len(ops)} endpoints, {len(schemas)} models)")


if __name__ == "__main__":
    main()
