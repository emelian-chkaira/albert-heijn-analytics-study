"""HTTP endpoints of the branches feature."""

from fastapi import APIRouter, Depends

from grocery.features.branches.api.schemas import BranchDetail, BranchRow
from grocery.features.branches.application.ports import BranchQueries

router = APIRouter(prefix="/api/branches", tags=["branches"])


def queries() -> BranchQueries:
    """Placeholder. The real implementation is plugged in by grocery/api/app.py."""
    raise NotImplementedError


@router.get("", response_model=list[BranchRow])
def branches(q: BranchQueries = Depends(queries)):
    """Every branch with its headline numbers, compared with the network."""
    return q.branches()


@router.get("/{store_id}", response_model=BranchDetail)
def detail(store_id: int, q: BranchQueries = Depends(queries)):
    """One branch: trend, category and customer mix against the network, risks, flyer prep."""
    return q.detail(store_id)
