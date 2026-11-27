"""HTTP endpoints for the analysis datasets: browse, profile, SQL, upload."""

import shutil
import tempfile
from pathlib import Path

from fastapi import APIRouter, Depends, File, Query, UploadFile
from fastapi.responses import Response

from grocery.features.warehouse.api.schemas import SqlIn
from grocery.features.warehouse.application.ports import DataQueries
from grocery.shared.config import get_settings
from grocery.shared.errors import InvalidRequestError

router = APIRouter(prefix="/api/data", tags=["data explorer"])


def queries() -> DataQueries:
    """Placeholder. The real implementation is plugged in by grocery/api/app.py."""
    raise NotImplementedError


@router.get("/datasets")
def datasets(data: DataQueries = Depends(queries)):
    return data.datasets()


@router.get("/datasets/{key}/rows")
def rows(
    key: str,
    page: int = Query(1, ge=1, le=1_000_000),
    size: int = Query(25, ge=1, le=200),
    data: DataQueries = Depends(queries),
):
    return data.rows(key, page, size)


@router.get("/datasets/{key}/profile")
def profile(key: str, data: DataQueries = Depends(queries)):
    return data.profile(key)


@router.post("/query")
def query(body: SqlIn, data: DataQueries = Depends(queries)):
    """Run one read-only SELECT. The chosen dataset is also available as ``data``."""
    return data.query(body.dataset, body.sql)


@router.post("/export")
def export(body: SqlIn, data: DataQueries = Depends(queries)):
    return Response(
        data.export_csv(body.dataset, body.sql),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="query.csv"'},
    )


@router.post("/upload", status_code=201)
def upload(file: UploadFile = File(...), data: DataQueries = Depends(queries)):
    """Add your own CSV or Excel file (for example an export of your receipts)."""
    limit = get_settings().max_upload_mb * 1024 * 1024
    if file.size is not None and file.size > limit:
        raise InvalidRequestError(f"File is larger than {get_settings().max_upload_mb} MB")
    name = file.filename or "upload.csv"
    with tempfile.TemporaryDirectory() as scratch:
        target = Path(scratch) / f"upload{Path(name).suffix.lower()}"
        with target.open("wb") as handle:
            shutil.copyfileobj(file.file, handle)
        if target.stat().st_size > limit:
            raise InvalidRequestError(f"File is larger than {get_settings().max_upload_mb} MB")
        return data.upload(name, target)


@router.delete("/datasets/{key}", status_code=204)
def delete(key: str, data: DataQueries = Depends(queries)):
    data.delete(key)
