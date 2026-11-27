"""HTTP endpoints of the experiment planner."""

from fastapi import APIRouter, Depends

from grocery.features.experiments.api.schemas import (
    BaselinesOut,
    SimulateIn,
    SimulationOut,
    SizeIn,
    SizeOut,
)
from grocery.features.experiments.application.ports import ShopperShares
from grocery.features.experiments.application.use_cases import PlanExperiment
from grocery.features.experiments.domain.ab_test import simulate

router = APIRouter(prefix="/api/experiments", tags=["experiments"])


def shares() -> ShopperShares:
    """Placeholder. The real implementation is plugged in by grocery/api/app.py."""
    raise NotImplementedError


@router.get("/baselines", response_model=BaselinesOut)
def baselines(data: ShopperShares = Depends(shares)):
    """The share of shoppers who buy each product in an average recent week."""
    return data.weekly_shares()


@router.post("/size", response_model=SizeOut)
def size(body: SizeIn):
    """How many shoppers each group needs, and the power at other sizes."""
    return PlanExperiment().execute(**body.model_dump())


@router.post("/simulate", response_model=SimulationOut)
def simulation(body: SimulateIn):
    """Run the experiment many times with a known truth: power, false alarms and peeking."""
    return simulate(**body.model_dump())
