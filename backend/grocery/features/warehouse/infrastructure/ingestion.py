"""Convert an uploaded CSV or Excel file to clean Parquet inside DuckDB."""

import re
import tempfile
import zipfile
from pathlib import Path

import duckdb
import pandas as pd

from grocery.features.warehouse.infrastructure.duck import literal, quote
from grocery.shared.errors import InvalidRequestError

MAX_UNZIPPED_BYTES = 300 * 1024 * 1024
MAX_COLUMNS = 200
DATE_FORMATS = "['%Y/%m/%d', '%d/%m/%Y', '%d-%m-%Y', '%m/%d/%Y']"  # Dutch order first


def snake_case(names: list[str]) -> list[str]:
    result: list[str] = []
    for index, name in enumerate(names):
        base = re.sub(r"[^0-9a-zA-Z]+", "_", str(name)).strip("_").lower() or f"column_{index + 1}"
        if base[0].isdigit():
            base = f"c_{base}"
        candidate, n = base, 2
        while candidate in result:
            candidate, n = f"{base}_{n}", n + 1
        result.append(candidate)
    return result


def _excel_to_csv(source: Path, target: Path) -> None:
    try:
        with zipfile.ZipFile(source) as archive:
            if sum(i.file_size for i in archive.infolist()) > MAX_UNZIPPED_BYTES:
                raise InvalidRequestError("Workbook expands to too much data; export it as CSV")
        with source.open("rb") as handle:
            pd.read_excel(handle, dtype=str, engine="openpyxl").to_csv(target, index=False)
    except InvalidRequestError:
        raise
    except Exception as exc:
        raise InvalidRequestError(f"Could not parse file: {type(exc).__name__}") from exc


def _load(conn: duckdb.DuckDBPyConnection, path: Path) -> None:
    error: Exception | None = None
    for encoding in ("utf-8", "latin-1"):
        try:
            conn.execute(
                f"CREATE OR REPLACE TABLE raw AS SELECT * FROM read_csv({literal(str(path))}, "
                f"header=true, all_varchar=true, encoding='{encoding}')"
            )
            return
        except duckdb.Error as exc:
            error = exc
    raise InvalidRequestError("Could not parse file: check that it is a well-formed CSV") from error


def _plan_column(conn, source: str, target: str) -> tuple[str | None, str | None]:
    """Choose an expression and log entry for one column, or (None, None) if it is empty."""
    text = f"NULLIF(trim({quote(source)}), '')"
    number = f"TRY_CAST(regexp_replace({text}, '[$€£,%\\s]', '', 'g') AS DOUBLE)"
    integer = f"TRY_CAST(regexp_replace({text}, '[$€£,\\s]', '', 'g') AS BIGINT)"
    date = f"COALESCE(TRY_CAST({text} AS TIMESTAMP), try_strptime({text}, {DATE_FORMATS}))"
    total, numbers, integers, dates, zeros, dated, fractional = conn.execute(
        f"SELECT count({text}), count({number}) FILTER (WHERE isfinite({number})), "
        f"count({integer}), count({date}), "
        f"count(*) FILTER (WHERE regexp_matches({text}, '^0[0-9]')), "
        f"count(*) FILTER (WHERE regexp_matches({text}, '[0-9]{{1,4}}[-/][0-9]{{1,2}}')), "
        f"count(*) FILTER (WHERE contains({text}, '.')) FROM raw"
    ).fetchone()
    if not total:
        return None, None
    threshold = 0.95 * total
    # Leading zeros mean an identifier (barcodes, account numbers), not a number.
    if numbers >= threshold and not zeros:
        whole = integers == numbers and not fractional
        expression, kind, parsed = (integer if whole else number), "number", numbers
    elif dated >= threshold and dates >= threshold:
        expression, kind, parsed = date, "date", dates
    else:
        return f"{text} AS {quote(target)}", None
    lost = total - parsed
    suffix = f"; {lost:,} unreadable value(s) set to missing" if lost else ""
    return f"{expression} AS {quote(target)}", f"Converted '{target}' to {kind}{suffix}"


def ingest(source: Path, filename: str, target: Path, max_rows: int) -> tuple[int, list[str]]:
    """Write cleaned data to ``target``; return the row count and the log of changes."""
    suffix = Path(filename).suffix.lower()
    if suffix not in {".csv", ".xlsx"}:
        raise InvalidRequestError("Only .csv and .xlsx files are supported")
    with tempfile.TemporaryDirectory(dir=target.parent) as scratch:
        if suffix == ".xlsx":
            converted = Path(scratch) / "sheet.csv"
            _excel_to_csv(source, converted)
            source = converted
        conn = duckdb.connect(f"{scratch}/ingest.db", config={"memory_limit": "1GB"})
        try:
            _load(conn, source)
            original = [r[0] for r in conn.execute("DESCRIBE raw").fetchall()]
            rows = conn.execute("SELECT count(*) FROM raw").fetchone()[0]
            if not rows:
                raise InvalidRequestError("The file contains no data")
            if rows > max_rows:
                raise InvalidRequestError(f"The file exceeds the {max_rows:,} row limit")
            if len(original) > MAX_COLUMNS:
                raise InvalidRequestError(f"The file has more than {MAX_COLUMNS} columns")

            names = snake_case(original)
            log = ["Column names tidied"] if names != original else []
            expressions = []
            for old, new in zip(original, names, strict=True):
                expression, entry = _plan_column(conn, old, new)
                if expression:
                    expressions.append(expression)
                if entry:
                    log.append(entry)
            if not expressions:
                raise InvalidRequestError("The file contains no data")
            if len(expressions) < len(original):
                log.append(f"Removed {len(original) - len(expressions)} empty column(s)")

            # Remove duplicate rows but keep the order the file had.
            conn.execute(
                f"CREATE TABLE numbered AS SELECT {', '.join(expressions)}, rowid AS _line "
                "FROM raw"
            )
            conn.execute(
                "CREATE TABLE cleaned AS SELECT * EXCLUDE (_first) FROM (SELECT * EXCLUDE "
                "(_line), min(_line) AS _first FROM numbered GROUP BY ALL) ORDER BY _first"
            )
            columns = conn.execute("DESCRIBE cleaned").fetchall()
            all_empty = " AND ".join(f"{quote(c[0])} IS NULL" for c in columns)
            conn.execute(f"DELETE FROM cleaned WHERE {all_empty}")
            kept = conn.execute("SELECT count(*) FROM cleaned").fetchone()[0]
            if kept < rows:
                log.append(f"Removed {rows - kept:,} empty or duplicate row(s)")
            conn.execute(
                f"COPY (SELECT * FROM cleaned) TO {literal(str(target))} "
                "(FORMAT parquet, COMPRESSION zstd)"
            )
            return kept, log
        finally:
            conn.close()
