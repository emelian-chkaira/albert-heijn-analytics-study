"""HTTP endpoints of the offers feature."""

from fastapi import APIRouter, Depends

from grocery.features.offers.api.schemas import OfferSummary
from grocery.features.offers.application.ports import OfferQueries

router = APIRouter(prefix="/api/offers", tags=["offers"])


def queries() -> OfferQueries:
    """Placeholder. The real implementation is plugged in by grocery/api/app.py."""
    raise NotImplementedError


@router.get("/summary", response_model=OfferSummary)
def summary(q: OfferQueries = Depends(queries)):
    """Offer counts and the result of the offline ranking test."""
    return q.summary()
