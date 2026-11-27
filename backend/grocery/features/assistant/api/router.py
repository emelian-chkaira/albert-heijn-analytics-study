"""HTTP endpoints of the assistant feature."""

from fastapi import APIRouter, Depends, Query

from grocery.features.assistant.api.schemas import HitOut, SearchOut
from grocery.features.assistant.application.use_cases import SearchDocs

router = APIRouter(prefix="/api/assistant", tags=["assistant"])


def search_docs() -> SearchDocs:
    """Placeholder. The real implementation is plugged in by grocery/api/app.py."""
    raise NotImplementedError


@router.get("/search", response_model=SearchOut)
def search(
    q: str = Query(min_length=2, max_length=300),
    k: int = Query(5, ge=1, le=10),
    use_case: SearchDocs = Depends(search_docs),
):
    """The passages of the project documentation closest in meaning to the question."""
    hits = use_case.execute(q, k)
    return SearchOut(
        query=q,
        hits=[HitOut(source=h.chunk.source, heading=h.chunk.heading, text=h.chunk.text,
                     score=round(h.score, 4)) for h in hits],
    )
