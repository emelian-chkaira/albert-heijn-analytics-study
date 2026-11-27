"""Database plumbing shared by every feature (SQLAlchemy 2.0).

Features define their own tables (``features/<name>/infrastructure/orm.py``) on
the ``Base`` declared here, so one ``create_all`` call builds the whole schema.
"""

from collections.abc import Iterator
from functools import lru_cache
from pathlib import Path

import pandas as pd
from sqlalchemy import Engine, create_engine, delete, insert
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from grocery.shared.config import get_settings


class Base(DeclarativeBase):
    """Parent class of every table the pipeline builds (dropped and rebuilt on each run)."""


class UserBase(DeclarativeBase):
    """Parent class of tables holding what the user created (KPIs, pinned charts).

    They live apart from ``Base`` so that re-running the pipeline never deletes them.
    """


def make_engine(url: str) -> Engine:
    if url.startswith("sqlite:///"):
        # SQLite keeps the whole database in one file; make sure its folder exists.
        Path(url.removeprefix("sqlite:///")).parent.mkdir(parents=True, exist_ok=True)
        # FastAPI answers requests from a thread pool, so allow cross-thread use.
        return create_engine(url, connect_args={"check_same_thread": False})
    return create_engine(url, pool_pre_ping=True)


@lru_cache
def get_engine() -> Engine:
    return make_engine(get_settings().database_url)


def get_session() -> Iterator[Session]:
    """One database session per web request, always closed afterwards."""
    session = sessionmaker(bind=get_engine(), expire_on_commit=False)()
    try:
        yield session
    finally:
        session.close()


def replace_rows(
    engine: Engine, table: type[Base], rows: pd.DataFrame, chunk: int = 20_000
) -> None:
    """Empty a table and fill it from a DataFrame, in one transaction.

    Used by every repository's ``save`` method. If anything fails half-way the
    transaction is rolled back and the old rows stay.
    """
    rows = rows.copy()
    for column in rows.columns:  # the database wants plain dates, not pandas timestamps
        if pd.api.types.is_datetime64_any_dtype(rows[column]):
            rows[column] = rows[column].dt.date
    records = rows.to_dict("records")
    with engine.begin() as connection:
        connection.execute(delete(table))
        for start in range(0, len(records), chunk):
            connection.execute(insert(table), records[start : start + chunk])
