"""The alarm queue, alert detail and acknowledgement, for signed-in supervisors."""

from __future__ import annotations

from datetime import timedelta
from enum import StrEnum
from typing import Annotated, Any

from fastapi import APIRouter, Query, Request

from ..auth import SupervisorAuth
from ..errors import NotFoundError
from ..models import Alert
from ..schemas import AckIn, AlertDetailOut, AlertOut
from ..services import alerts as alert_service
from ..services.fleet import operator_names
from ..services.shelving import shelf_index
from .deps import LiveType, hub, in_transaction, live, now
from .views import alert_detail, to_out

router = APIRouter(prefix="/api/v1/alerts")

RECENT_HOURS = 12


class AlertScope(StrEnum):
    OPEN = "open"
    SHELVED = "shelved"
    RECENT = "recent"


@router.get("")
async def list_alerts(
    request: Request,
    _who: SupervisorAuth,
    scope: AlertScope = AlertScope.OPEN,
    limit: Annotated[int, Query(ge=1, le=500)] = 100,
) -> list[AlertOut]:
    moment = now(request)
    since = moment - timedelta(hours=RECENT_HOURS)

    def work(session: Any) -> list[AlertOut]:
        names, shelves = operator_names(session), shelf_index(session, moment)
        if scope == AlertScope.OPEN:
            rows = alert_service.open_queue(session, shelves)
        elif scope == AlertScope.SHELVED:
            rows = alert_service.shelved_queue(session, shelves)
        else:
            rows = list(alert_service.recent(session, since, limit))
        return [to_out(alert, names, shelves) for alert in rows[:limit]]

    return await in_transaction(request, work)


@router.get("/{alert_id}")
async def get_alert(alert_id: int, request: Request, _who: SupervisorAuth) -> AlertDetailOut:
    moment = now(request)

    def work(session: Any) -> AlertDetailOut:
        alert = session.get(Alert, alert_id)
        if alert is None:
            raise NotFoundError()
        return alert_detail(session, alert, operator_names(session), shelf_index(session, moment))

    return await in_transaction(request, work)


@router.post("/{alert_id}/acknowledge")
async def acknowledge(alert_id: int, body: AckIn, request: Request, who: SupervisorAuth) -> AlertOut:
    moment = now(request)

    def work(session: Any) -> AlertOut:
        alert = alert_service.acknowledge(session, alert_id, who, body, moment)
        session.flush()
        return to_out(alert, operator_names(session), shelf_index(session, moment))

    result = await in_transaction(request, work)
    hub(request).publish(live(LiveType.ALERT, "alert", result.model_dump(mode="json")))
    return result
