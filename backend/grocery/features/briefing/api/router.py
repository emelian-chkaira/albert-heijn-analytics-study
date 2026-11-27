"""HTTP endpoint: download the business briefing."""

from fastapi import APIRouter, Depends
from fastapi.responses import Response

from grocery.features.briefing.application.ports import BriefingWriter

router = APIRouter(prefix="/api", tags=["briefing"])


def writer() -> BriefingWriter:
    """Placeholder. The real implementation is plugged in by grocery/api/app.py."""
    raise NotImplementedError


@router.get("/briefing.pdf")
def briefing(source: BriefingWriter = Depends(writer)):
    return Response(
        source.pdf(),
        media_type="application/pdf",
        headers={"Content-Disposition": 'attachment; filename="business-briefing.pdf"'},
    )
