"""HTTP endpoints of the customers feature."""

from fastapi import APIRouter, Depends, Query

from grocery.features.customers.api.schemas import CustomerDetail, CustomerList
from grocery.features.customers.application.ports import CustomerQueries

router = APIRouter(prefix="/api/customers", tags=["customers"])


def queries() -> CustomerQueries:
    """Placeholder. The real implementation is plugged in by grocery/api/app.py."""
    raise NotImplementedError


@router.get("", response_model=CustomerList)
def customers(
    segment_id: int | None = None,
    store_id: int | None = None,
    lapsing: bool = False,
    limit: int = Query(25, ge=1, le=100),
    offset: int = Query(0, ge=0),
    q: CustomerQueries = Depends(queries),
):
    """Paged list of customers, highest weekly spend first."""
    return q.page(segment_id, store_id, lapsing, limit, offset)


@router.get("/{customer_id}", response_model=CustomerDetail)
def customer(customer_id: int, q: CustomerQueries = Depends(queries)):
    """Profile, spend history, favourite products and offers of one customer."""
    return q.detail(customer_id)
