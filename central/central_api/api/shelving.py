"""Shelving endpoints: shelve a nuisance alarm point for a limited time, list active shelves, unshelve early.

Every change is announced to the dashboards: the shelf itself, and every waiting alert of that point, which leaves
the queue when shelved and comes back when the shelf ends.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

from fastapi import APIRouter, Request
from sqlalchemy.orm import Session

from ..auth import SupervisorAuth
from ..models import Shelf
from ..schemas import ShelfOut, ShelveIn
from ..services import shelving
from ..services.fleet import operator_names
from .deps import LiveType, hub, in_transaction, live, now
from .views import to_out

router = APIRouter(prefix="/api/v1")


def shelf_messages(session: Session, shelf: Shelf, moment: datetime) -> tuple[ShelfOut, list[dict[str, Any]]]:
    """The shelf as the API returns it, plus the live messages that tell every dashboard what changed."""
    alerts = shelving.open_alerts_of(session, (shelf.truck_id, shelf.kind))
    index, names = shelving.shelf_index(session, moment), operator_names(session)
    out = shelving.shelf_out(shelf, moment, len(alerts))
    messages = [live(LiveType.SHELF, "shelf", out.model_dump(mode="json"))]
    messages += [live(LiveType.ALERT, "alert", to_out(alert, names, index).model_dump(mode="json")) for alert in alerts]
    return out, messages


@router.post("/alerts/{alert_id}/shelve")
async def shelve(alert_id: int, body: ShelveIn, request: Request, who: SupervisorAuth) -> ShelfOut:
    moment = now(request)

    def work(session: Any) -> tuple[ShelfOut, list[dict[str, Any]]]:
        return shelf_messages(session, shelving.shelve(session, alert_id, who, body, moment), moment)

    result, messages = await in_transaction(request, work)
    for message in messages:
        hub(request).publish(message)
    return result


@router.get("/shelves")
async def shelves(request: Request, _who: SupervisorAuth) -> list[ShelfOut]:
    moment = now(request)
    return await in_transaction(request, lambda session: shelving.list_shelves(session, moment))


@router.post("/shelves/{shelf_id}/unshelve")
async def unshelve(shelf_id: int, request: Request, who: SupervisorAuth) -> ShelfOut:
    moment = now(request)

    def work(session: Any) -> tuple[ShelfOut, list[dict[str, Any]]]:
        return shelf_messages(session, shelving.unshelve(session, shelf_id, who, moment), moment)

    result, messages = await in_transaction(request, work)
    for message in messages:
        hub(request).publish(message)
    return result
