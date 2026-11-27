"""HTTP endpoints of the flyer feature."""

from fastapi import APIRouter, Depends

from grocery.features.flyer.api.schemas import BranchOrderOut, FlyerOut
from grocery.features.flyer.application.ports import FlyerQueries

router = APIRouter(prefix="/api/flyer", tags=["flyer"])


def queries() -> FlyerQueries:
    """Placeholder. The real implementation is plugged in by grocery/api/app.py."""
    raise NotImplementedError


@router.get("", response_model=FlyerOut)
def flyer(q: FlyerQueries = Depends(queries)):
    """Next week's suggested flyer, with the expected effect of every item."""
    return q.flyer()


@router.get("/orders", response_model=list[BranchOrderOut])
def orders(store_id: int | None = None, q: FlyerQueries = Depends(queries)):
    """Per branch: expected flyer demand and how many units to add to the shelf."""
    return q.orders(store_id)
