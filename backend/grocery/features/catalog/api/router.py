"""HTTP endpoints of the catalog feature."""

from fastapi import APIRouter, Depends

from grocery.features.catalog.api.schemas import MetaOut
from grocery.features.catalog.application.ports import CatalogQueries

router = APIRouter(prefix="/api", tags=["catalog"])


def queries() -> CatalogQueries:
    """Placeholder. The real implementation is plugged in by grocery/api/app.py."""
    raise NotImplementedError


@router.get("/meta", response_model=MetaOut)
def meta(q: CatalogQueries = Depends(queries)):
    """Stores, products, categories and the date range of the data."""
    return q.meta()
