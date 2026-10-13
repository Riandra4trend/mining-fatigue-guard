"""Endpoints for cab devices: event batches, heartbeats and the configuration they run."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Request, Response
from pydantic import BaseModel

from guard_contracts.config import EdgeConfig
from guard_contracts.events import MAX_BATCH, Heartbeat, IngestResponse

from ..auth import DeviceAuth
from ..errors import BatchTooLargeError
from ..services import config as config_service
from ..services.fleet import one_truck, operator_names
from ..services.ingest import ingest_events, record_heartbeat
from ..services.shelving import shelf_index
from .deps import LiveType, hub, in_transaction, live, now, settings, site
from .views import event_out, to_out

router = APIRouter(prefix="/api/v1")


class EventBatch(BaseModel):
    events: list[Any]


@router.post("/ingest/events")
async def ingest(batch: EventBatch, request: Request, device: DeviceAuth) -> IngestResponse:
    if len(batch.events) > MAX_BATCH:
        raise BatchTooLargeError({"max": MAX_BATCH})
    moment, config = now(request), settings(request)

    def work(session: Any) -> tuple[IngestResponse, list[dict[str, Any]]]:
        outcome = ingest_events(session, device, batch.events, moment, config.late_event_seconds)
        names, shelves = operator_names(session), shelf_index(session, moment)
        messages = [
            live(LiveType.ALERT, "alert", to_out(alert, names, shelves).model_dump(mode="json"))
            for alert in outcome.alerts
        ]
        messages += [live(LiveType.EVENT, "event", event_out(row).model_dump(mode="json")) for row in outcome.records]
        return IngestResponse(results=outcome.results), messages

    response, messages = await in_transaction(request, work)
    for message in messages:
        hub(request).publish(message)
    return response


@router.post("/ingest/heartbeat")
async def heartbeat(beat: Heartbeat, request: Request, device: DeviceAuth) -> dict[str, str]:
    moment, config = now(request), settings(request)

    def work(session: Any) -> dict[str, Any] | None:
        if record_heartbeat(session, device, beat, moment) is None:
            return None
        truck = one_truck(session, beat.truck_id, moment, config.online_seconds, config.delayed_seconds)
        return None if truck is None else live(LiveType.TRUCK, "truck", truck.model_dump(mode="json"))

    message = await in_transaction(request, work)
    if message is not None:
        hub(request).publish(message)
    return {"status": "ok"}


@router.get("/edge/config", response_model=None)
async def edge_config(request: Request, _device: DeviceAuth) -> EdgeConfig | Response:
    moment, layout = now(request), site(request)
    config = await in_transaction(
        request, lambda session: config_service.edge_config(config_service.current(session, moment), layout)
    )
    etag = f'"{config.version}"'
    if request.headers.get("If-None-Match") == etag:
        return Response(status_code=304, headers={"ETag": etag})
    return Response(config.model_dump_json(), media_type="application/json", headers={"ETag": etag})
