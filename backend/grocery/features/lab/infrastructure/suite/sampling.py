"""Load a bounded, reproducible sample into pandas for statistical modelling."""

import pandas as pd

from grocery.features.warehouse.infrastructure.duck import Warehouse
from grocery.shared.errors import InvalidRequestError

MAX_LEVELS = 60


def load(db: Warehouse, columns: list[str], limit: int = 50_000) -> tuple[pd.DataFrame, list[str]]:
    """Complete rows for ``columns``, plus notes on what was done to them."""
    if not columns:
        raise InvalidRequestError("Choose at least one column")
    quoted = {c: db.column(c) for c in columns}
    for name in columns:
        if db.schema[name] == "date":
            raise InvalidRequestError(f"'{name}' is a date; choose numbers or categories")
    complete = " AND ".join(f"{q} IS NOT NULL" for q in quoted.values())
    source = f"SELECT {', '.join(quoted.values())} FROM data WHERE {complete}"
    total = int(db.fetch(f"SELECT count(*) AS n FROM ({source})")["n"][0])
    notes = []
    if total > limit:
        source = f"SELECT * FROM ({source}) USING SAMPLE reservoir({limit} ROWS) REPEATABLE (42)"
        notes.append(f"Used a random sample of {limit:,} of {total:,} rows.")
    frame = db.fetch(source)
    if len(frame) < 30:
        raise InvalidRequestError("Need at least 30 complete rows")
    return frame, notes


def design_matrix(db: Warehouse, frame: pd.DataFrame, predictors: list[str]) -> pd.DataFrame:
    """Numbers as they are; categories as 0/1 columns with one level left out."""
    numeric = [p for p in predictors if db.schema[p] == "number"]
    categorical = [p for p in predictors if p not in numeric]
    for name in categorical:
        if frame[name].nunique() > MAX_LEVELS:
            raise InvalidRequestError(f"'{name}' has more than {MAX_LEVELS} different values")
    parts = [frame[numeric].astype(float)]
    if categorical:
        parts.append(pd.get_dummies(
            frame[categorical].astype(str), prefix_sep=" = ", drop_first=True, dtype=float
        ))
    matrix = pd.concat(parts, axis=1)
    matrix = matrix.loc[:, matrix.nunique() > 1]
    if matrix.empty:
        raise InvalidRequestError("The predictors do not vary")
    return matrix
