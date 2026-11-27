"""Errors that any layer may raise. The web layer turns them into HTTP codes.

Keeping them here (and not using FastAPI's HTTPException in the inner layers)
means the business code does not know it is being served over HTTP.
"""


class NotFoundError(Exception):
    """The requested thing does not exist (becomes HTTP 404)."""


class NotReadyError(Exception):
    """The pipeline has not produced what is needed yet (becomes HTTP 503)."""


class InvalidRequestError(Exception):
    """The request makes no sense for this data (becomes HTTP 400)."""
