"""``GET /health``: status and product version. ``/api/v1/health`` is the same answer under the API prefix, so the
dashboard can reach it through the one proxied path while its own ``/health`` reports the dashboard build."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Request
from sqlalchemy import text

from guard_contracts.version import app_version

from .deps import hub, in_transaction, now

router = APIRouter()


@router.get("/health")
@router.get("/api/v1/health")
async def health(request: Request) -> dict[str, Any]:
    await in_transaction(request, lambda session: session.execute(text("SELECT 1")))
    return {
        "status": "ok",
        "service": "central",
        "version": app_version(),
        "database": "ok",
        "dashboards_connected": hub(request).connections,
        "time": now(request).isoformat(),
    }
