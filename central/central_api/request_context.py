"""Request ids and one access line per request. ``X-Request-ID`` is taken from the caller when it looks sane."""

from __future__ import annotations

import logging
import re
import time
import uuid
from collections.abc import Awaitable, Callable

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware

from guard_contracts.logs import REQUEST_ID

from .errors import envelope
from .messages import ErrorCode

log = logging.getLogger("central_api.access")

REQUEST_ID_HEADER = "X-Request-ID"
SAFE_ID = re.compile(r"^[A-Za-z0-9._-]{8,64}$")
QUIET_PATHS = frozenset({"/health", "/api/v1/health", "/api/v1/ingest/heartbeat"})


class RequestContextMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next: Callable[[Request], Awaitable[Response]]) -> Response:
        incoming = request.headers.get(REQUEST_ID_HEADER, "")
        request_id = incoming if SAFE_ID.match(incoming) else uuid.uuid4().hex
        token = REQUEST_ID.set(request_id)
        started = time.perf_counter()
        try:
            try:
                response = await call_next(request)
            except Exception:
                log.error("unhandled error", exc_info=True)
                response = envelope(500, ErrorCode.INTERNAL_ERROR)
            response.headers[REQUEST_ID_HEADER] = request_id
            quiet = request.method == "GET" or request.url.path in QUIET_PATHS
            level = logging.DEBUG if quiet and response.status_code < 400 else logging.INFO
            log.log(
                level,
                "request",
                extra={
                    "method": request.method,
                    "path": request.url.path,
                    "status": response.status_code,
                    "duration_ms": round((time.perf_counter() - started) * 1000, 1),
                },
            )
            return response
        finally:
            REQUEST_ID.reset(token)
