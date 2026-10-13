"""Fleet status, the event log, the site layout and the signed-in session, for supervisors."""

from __future__ import annotations

from typing import Annotated, Any

from fastapi import APIRouter, Query, Request
from sqlalchemy import select

from guard_contracts.site import SiteLayout
from guard_contracts.version import app_version

from ..auth import SupervisorAuth
from ..errors import NotFoundError
from ..models import EventRow
from ..schemas import EventOut, SessionOut, TruckOut
from ..services.fleet import list_trucks, one_truck
from .deps import in_transaction, now, settings, site
from .views import event_out

router = APIRouter(prefix="/api/v1")


@router.get("/trucks")
async def trucks(request: Request, _who: SupervisorAuth) -> list[TruckOut]:
    moment, config = now(request), settings(request)
    return await in_transaction(
        request, lambda session: list_trucks(session, moment, config.online_seconds, config.delayed_seconds)
    )


@router.get("/trucks/{truck_id}")
async def truck(truck_id: str, request: Request, _who: SupervisorAuth) -> TruckOut:
    moment, config = now(request), settings(request)
    result = await in_transaction(
        request, lambda session: one_truck(session, truck_id, moment, config.online_seconds, config.delayed_seconds)
    )
    if result is None:
        raise NotFoundError()
    return result


@router.get("/events")
async def events(
    request: Request,
    _who: SupervisorAuth,
    truck_id: str | None = None,
    kind: str | None = None,
    limit: Annotated[int, Query(ge=1, le=500)] = 50,
) -> list[EventOut]:
    def work(session: Any) -> list[EventOut]:
        query = select(EventRow).order_by(EventRow.occurred_at.desc()).limit(limit)
        if truck_id is not None:
            query = query.where(EventRow.truck_id == truck_id)
        if kind is not None:
            query = query.where(EventRow.kind == kind)
        return [event_out(row) for row in session.scalars(query)]

    return await in_transaction(request, work)


@router.get("/site")
async def site_layout(request: Request, _who: SupervisorAuth) -> SiteLayout:
    return site(request)


@router.get("/session")
async def session_info(request: Request, who: SupervisorAuth) -> SessionOut:
    return SessionOut(
        supervisor_id=who.supervisor_id,
        display_name=who.display_name,
        site_name=site(request).name,
        version=app_version(),
    )
