"""HTTP endpoints of the dataset feature: browse the data behind the dashboard."""

from fastapi import APIRouter, Depends

from grocery.features.dataset.api.schemas import RowsOut, TableOut
from grocery.features.dataset.application.ports import DatasetQueries
from grocery.features.dataset.domain.catalogue import DEFAULT_PAGE_SIZE

router = APIRouter(prefix="/api/dataset", tags=["dataset"])


def queries() -> DatasetQueries:
    """Placeholder. The real implementation is plugged in by grocery/api/app.py."""
    raise NotImplementedError


@router.get("", response_model=list[TableOut])
def tables(q: DatasetQueries = Depends(queries)):
    """Every table with its origin (real, simulated, model output), row count and columns."""
    return q.tables()


@router.get("/{table}", response_model=RowsOut)
def rows(
    table: str,
    page: int = 1,
    size: int = DEFAULT_PAGE_SIZE,
    q: DatasetQueries = Depends(queries),
):
    """One page of rows of one table, in primary-key order."""
    return q.rows(table, page, size)
