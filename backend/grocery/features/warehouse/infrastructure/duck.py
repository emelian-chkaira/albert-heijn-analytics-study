"""DuckDB over Parquet files: data is scanned from disk, not loaded into memory.

Sandbox: only the listed files are readable, configuration is locked, SQL typed by
a user must be a single query, and runtime, memory and result size are capped.
"""

import tempfile
import threading
from pathlib import Path

import duckdb
import pandas as pd
import sqlglot
from sqlglot import exp

from grocery.shared.errors import InvalidRequestError

MAIN_VIEW = "data"


def validate(query: str) -> None:
    try:
        statements = sqlglot.parse(query, read="duckdb")
    except sqlglot.errors.SqlglotError as exc:
        raise InvalidRequestError(f"Invalid SQL: {str(exc)[:300]}") from exc
    if len(statements) != 1 or not isinstance(statements[0], exp.Query):
        raise InvalidRequestError("Only a single SELECT query is allowed")


def quote(identifier: str) -> str:
    return '"' + identifier.replace('"', '""') + '"'


def literal(value: str) -> str:
    return "'" + value.replace("'", "''") + "'"


def kind_of(sql_type: str) -> str:
    if sql_type == "BOOLEAN":
        return "boolean"
    if sql_type.startswith(("TIMESTAMP", "DATE")):
        return "date"
    if sql_type.startswith(
        ("BIGINT", "INTEGER", "DOUBLE", "FLOAT", "HUGEINT", "DECIMAL", "SMALLINT", "TINYINT", "U")
    ) and not sql_type.startswith("UUID"):
        return "number"
    return "text"


class Warehouse:
    """``files`` become views of the same name; ``main`` is also visible as ``data``."""

    def __init__(
        self,
        files: dict[str, Path],
        main: str,
        timeout_s: float = 90,
        memory_limit: str = "2GB",
        max_rows: int = 500,
        threads: int = 4,
    ) -> None:
        self.key = main
        self.timeout_s = timeout_s
        self.max_rows = max_rows
        paths = {name: literal(str(path.resolve())) for name, path in files.items()}
        # A query too big for memory continues on disk. Each connection gets its own folder:
        # DuckDB's default is inside the current folder, which a server may not write to.
        self._spill = tempfile.TemporaryDirectory(prefix="grocery-sql-")
        config = {
            "memory_limit": memory_limit,
            "threads": threads,
            "temp_directory": self._spill.name,
            "max_temp_directory_size": "1GB",
        }
        self.conn = duckdb.connect(":memory:", config=config)
        self.conn.execute(f"SET allowed_paths = [{', '.join(paths.values())}]")
        self.conn.execute("SET enable_external_access = false")
        for name, path in paths.items():
            self.conn.execute(f"CREATE VIEW {quote(name)} AS SELECT * FROM read_parquet({path})")
        self.conn.execute(f"CREATE VIEW {MAIN_VIEW} AS SELECT * FROM {quote(main)}")
        self.conn.execute("SET lock_configuration = true")
        self.schema = {
            row[0]: kind_of(row[1])
            for row in self.conn.execute(f"DESCRIBE {MAIN_VIEW}").fetchall()
        }

    def column(self, name: str, kind: str | None = None) -> str:
        """Check a column exists (and has the kind) and return it quoted."""
        if name not in self.schema:
            raise InvalidRequestError(
                f"Unknown column '{name}'. Available: {', '.join(self.schema)}"
            )
        if kind and self.schema[name] != kind:
            raise InvalidRequestError(f"Column '{name}' is not a {kind} column")
        return quote(name)

    def fetch(self, sql: str, params: list | None = None, limit: int | None = None):
        """Run SQL built by the application (not typed by a user)."""
        timer = threading.Timer(self.timeout_s, self.conn.interrupt)
        timer.start()
        try:
            cursor = self.conn.execute(sql, params or [])
            names = [d[0] for d in cursor.description]
            rows = cursor.fetchall() if limit is None else cursor.fetchmany(limit)
            return pd.DataFrame(rows, columns=names)
        except duckdb.InterruptException as exc:
            raise InvalidRequestError("Query timed out") from exc
        except duckdb.Error as exc:
            raise InvalidRequestError(f"Query failed: {str(exc)[:300]}") from exc
        finally:
            timer.cancel()

    def query(self, sql: str, limit: int | None = None) -> pd.DataFrame:
        """Run untrusted SQL."""
        validate(sql)
        return self.fetch(sql, limit=limit or self.max_rows)

    def close(self) -> None:
        self.conn.close()
        self._spill.cleanup()

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()
