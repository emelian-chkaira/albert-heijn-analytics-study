"""HTTP endpoints: KPIs with targets, and the pinned dashboard."""

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from grocery.features.kpis.application.ports import KpiBoard

router = APIRouter(prefix="/api", tags=["kpis and dashboard"])


def board() -> KpiBoard:
    """Placeholder. The real implementation is plugged in by grocery/api/app.py."""
    raise NotImplementedError


class KpiIn(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    metric: str = Field(max_length=40)
    target: float = Field(ge=-1e12, le=1e12)
    direction: str = Field("up", pattern="^(up|down)$")
    category: str | None = Field(None, max_length=80)
    branch: str | None = Field(None, max_length=120)


class PinIn(BaseModel):
    title: str = Field(min_length=1, max_length=120)
    dataset: str = Field(max_length=40)
    analysis: str = Field(max_length=60)
    inputs: dict = Field(default_factory=dict)


@router.get("/kpis")
def kpis(items: KpiBoard = Depends(board)):
    return items.kpis()


@router.post("/kpis", status_code=201)
def add_kpi(body: KpiIn, items: KpiBoard = Depends(board)):
    return items.add_kpi(**body.model_dump())


@router.delete("/kpis/{kpi_id}", status_code=204)
def delete_kpi(kpi_id: int, items: KpiBoard = Depends(board)):
    items.delete_kpi(kpi_id)


@router.get("/pins")
def pins(items: KpiBoard = Depends(board)):
    return items.pins()


@router.post("/pins", status_code=201)
def add_pin(body: PinIn, items: KpiBoard = Depends(board)):
    return items.add_pin(**body.model_dump())


@router.delete("/pins/{pin_id}", status_code=204)
def delete_pin(pin_id: int, items: KpiBoard = Depends(board)):
    items.delete_pin(pin_id)
