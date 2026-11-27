"""The two things an analysis can show: a table and a chart.

They are plain dictionaries with no drawing library in them, so the same result
can be drawn by the web page, written into the PDF or read by the analyst.
"""

import json

import pandas as pd


def records(frame: pd.DataFrame) -> list[dict]:
    """JSON-safe rows (handles missing values, timestamps and numpy numbers)."""
    return json.loads(frame.to_json(orient="records", date_format="iso", default_handler=str))


def table(title: str, frame: pd.DataFrame) -> dict:
    return {
        "type": "table",
        "title": title,
        "columns": [str(c) for c in frame.columns],
        "rows": records(frame),
    }


def chart(
    title: str,
    kind: str,
    frame: pd.DataFrame,
    x: str,
    series: list[str],
    band: tuple[str, str] | None = None,
) -> dict:
    """``kind`` is bar, line or scatter. ``band`` names a low and a high column to shade."""
    columns = [x, *series, *(band or ())]
    return {
        "type": "chart",
        "title": title,
        "kind": kind,
        "x": x,
        "series": series,
        "band": list(band) if band else None,
        "data": records(frame[list(dict.fromkeys(columns))]),
    }


def heatmap(title: str, frame: pd.DataFrame) -> dict:
    values = frame.astype(object).where(frame.notna(), None).values.tolist()
    return {
        "type": "heatmap",
        "title": title,
        "rows": [str(i) for i in frame.index],
        "columns": [str(c) for c in frame.columns],
        "values": values,
    }


def result(summary: list[str], *artifacts: dict) -> dict:
    return {"summary": summary, "artifacts": list(artifacts)}
