"""HTTP endpoints of the AI analyst."""

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from grocery.features.analyst.application.ports import Analyst

router = APIRouter(prefix="/api/analyst", tags=["analyst"])


def analyst() -> Analyst:
    """Placeholder. The real implementation is plugged in by grocery/api/app.py."""
    raise NotImplementedError


class Exchange(BaseModel):
    question: str = Field(max_length=2000)
    answer: str = Field(max_length=8000)


class AskIn(BaseModel):
    question: str = Field(min_length=2, max_length=2000)
    history: list[Exchange] = Field(default_factory=list, max_length=6)


@router.get("/status")
def status(service: Analyst = Depends(analyst)):
    return {"mode": service.mode}


@router.post("/ask")
def ask(body: AskIn, service: Analyst = Depends(analyst)):
    """Answer a question with tools; returns the text plus the tables and charts used."""
    return service.ask(body.question, [(h.question, h.answer) for h in body.history])
