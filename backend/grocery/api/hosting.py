"""What changes when the app is put on the public internet.

* The app has no login, so a public copy must not let visitors change anything.
  Reading is allowed; a POST is allowed only if it is on the list of calculations
  that store nothing. A new endpoint is therefore blocked until somebody adds it.
* One server can also serve the built web pages, so no separate web server is needed.
"""

import asyncio
import re
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse

READ_METHODS = {"GET", "HEAD", "OPTIONS"}

CALCULATIONS = re.compile(
    r"^/api/(forecast/what-if|data/query|data/export|lab/analyses/[a-z0-9_]+"
    r"|analyst/ask|planner/plan|experiments/size|experiments/simulate)$"
)

BLOCKED = "This is a public demo: saving, uploading, publishing and deleting are switched off."


def add_mode(app: FastAPI, public_demo: bool, document_search: bool = True) -> None:
    """Tell the web pages which mode they are in, and enforce it."""

    @app.get("/api/mode", tags=["meta"])
    def mode() -> dict:
        return {"public_demo": public_demo, "document_search": document_search}

    if not public_demo:
        return

    # A small server cannot afford two heavy calculations at once, so they queue.
    one_at_a_time = asyncio.Semaphore(1)

    @app.middleware("http")
    async def read_only(request: Request, call_next):
        calculation = request.method == "POST" and CALCULATIONS.match(request.url.path)
        if request.method not in READ_METHODS and not calculation:
            return JSONResponse(status_code=403, content={"detail": BLOCKED})
        if calculation:
            async with one_at_a_time:
                return await call_next(request)
        return await call_next(request)


def add_web_pages(app: FastAPI, folder: Path) -> None:
    """Serve the built single-page app. Register this after every API route."""
    root = folder.resolve()

    @app.get("/{path:path}", include_in_schema=False)
    def page(path: str):
        if path == "api" or path.startswith("api/"):
            return JSONResponse(status_code=404, content={"detail": "Not found"})
        file = (root / path).resolve()
        if path and file.is_relative_to(root) and file.is_file():
            # Built files carry a hash in their name, so they never change.
            forever = {"Cache-Control": "public, max-age=31536000, immutable"}
            return FileResponse(file, headers=forever if path.startswith("assets/") else None)
        # Any other address is a page of the app: the browser's router handles it.
        return FileResponse(root / "index.html", headers={"Cache-Control": "no-cache"})
