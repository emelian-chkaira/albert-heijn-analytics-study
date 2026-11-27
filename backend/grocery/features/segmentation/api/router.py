"""HTTP endpoints of the segmentation feature."""

from fastapi import APIRouter, Depends, Query

from grocery.features.segmentation.api.schemas import ScatterPoint, SegmentOut
from grocery.features.segmentation.application.ports import SegmentQueries

router = APIRouter(prefix="/api/segments", tags=["segments"])


def queries() -> SegmentQueries:
    """Placeholder. The real implementation is plugged in by grocery/api/app.py."""
    raise NotImplementedError


@router.get("", response_model=list[SegmentOut])
def segments(q: SegmentQueries = Depends(queries)):
    """Every segment with its profile and the offers prepared for it."""
    return q.segments()


@router.get("/scatter", response_model=list[ScatterPoint])
def scatter(limit: int = Query(1500, ge=100, le=5000), q: SegmentQueries = Depends(queries)):
    """2-D positions of customers for the segment map."""
    return q.scatter(limit)


@router.get("/report")
def report(q: SegmentQueries = Depends(queries)) -> dict:
    """Diagnostics of the clustering run."""
    return q.report()
