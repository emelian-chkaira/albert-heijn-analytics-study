"""HTTP endpoints of the overview feature."""

from fastapi import APIRouter, Depends

from grocery.features.overview.api.schemas import OverviewOut
from grocery.features.overview.application.ports import OverviewQueries

router = APIRouter(prefix="/api", tags=["overview"])


def queries() -> OverviewQueries:
    """Placeholder. The real implementation is plugged in by grocery/api/app.py."""
    raise NotImplementedError


@router.get("/health")
def health() -> dict[str, str]:
    """Used by Docker and monitoring to check that the API is alive."""
    return {"status": "ok"}


@router.get("/overview", response_model=OverviewOut)
def overview(q: OverviewQueries = Depends(queries)):
    """The headline numbers of the first screen."""
    return q.overview()
