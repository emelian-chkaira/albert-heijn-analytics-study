"""HTTP endpoints of the analytics lab."""

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from grocery.features.lab.application.use_cases import RunAnalysis

router = APIRouter(prefix="/api/lab", tags=["analytics lab"])


def run_analysis() -> RunAnalysis:
    """Placeholder. The real implementation is plugged in by grocery/api/app.py."""
    raise NotImplementedError


class RunIn(BaseModel):
    dataset: str = Field(max_length=40)
    inputs: dict = Field(default_factory=dict)


@router.get("/analyses")
def analyses(use_case: RunAnalysis = Depends(run_analysis)):
    """Every analysis with the inputs it needs and a ready-made example."""
    return use_case.specs()


@router.post("/analyses/{key}")
def run(key: str, body: RunIn, use_case: RunAnalysis = Depends(run_analysis)):
    return use_case.execute(body.dataset, key, body.inputs)
