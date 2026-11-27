"""Small JSON documents written by the pipeline (diagnostics, run information)."""

import pandas as pd
from sqlalchemy import JSON, Engine
from sqlalchemy.orm import Mapped, Session, mapped_column

from grocery.shared.database import Base, replace_rows


class ReportRow(Base):
    __tablename__ = "reports"
    key: Mapped[str] = mapped_column(primary_key=True)
    payload: Mapped[dict] = mapped_column(JSON)


def save_reports(engine: Engine, reports: dict[str, dict]) -> None:
    replace_rows(
        engine, ReportRow, pd.DataFrame({"key": reports.keys(), "payload": reports.values()})
    )


def load_report(session: Session, key: str) -> dict:
    row = session.get(ReportRow, key)
    return row.payload if row else {}
