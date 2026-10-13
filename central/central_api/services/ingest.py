"""Device ingest: events (idempotent, validated one by one) and heartbeats (latest only).

Each event in a batch is validated on its own, so one malformed event is rejected with a code while the rest of the
batch is stored. The idempotency key is unique in the database as well as checked first, so even two concurrent
retries of the same event store it once.
"""

from __future__ import annotations

import base64
import binascii
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from guard_contracts.events import EPISODE_TYPES, EdgeEvent, Heartbeat, IngestItemResult, IngestStatus

from ..auth import DeviceIdentity
from ..errors import AppError
from ..messages import ErrorCode
from ..models import Alert, EventRow, TruckStatus
from .alerts import rebuild


class DeviceMismatchError(AppError):
    status_code = 403
    code = ErrorCode.DEVICE_MISMATCH


@dataclass
class IngestOutcome:
    results: list[IngestItemResult] = field(default_factory=list)
    alerts: list[Alert] = field(default_factory=list)
    records: list[EventRow] = field(default_factory=list)


def _row(event: EdgeEvent, now: datetime, late_after_s: float) -> EventRow:
    snapshot = None
    if event.snapshot is not None:
        try:
            snapshot = base64.b64decode(event.snapshot.jpeg_base64, validate=True)
        except (binascii.Error, ValueError):
            snapshot = None
    position = event.position
    return EventRow(
        idempotency_key=event.idempotency_key,
        device_id=event.device_id,
        truck_id=event.truck_id,
        operator_id=event.operator_id,
        sequence=event.sequence,
        type=event.type.value,
        kind=event.kind.value,
        severity=event.severity.value,
        episode_id=event.episode_id,
        occurrences=event.occurrences,
        causes=[cause.value for cause in event.causes],
        occurred_at=event.occurred_at,
        received_at=now,
        late=(now - event.occurred_at).total_seconds() > late_after_s,
        x=None if position is None else position.x,
        y=None if position is None else position.y,
        speed_kmh=None if position is None else position.speed_kmh,
        zone_id=event.zone_id,
        metrics=event.metrics,
        trace=None if event.trace is None else event.trace.model_dump(),
        snapshot_jpeg=snapshot,
        snapshot_blurred=None if event.snapshot is None else event.snapshot.blurred,
        config_version=event.config_version,
        agent_version=event.agent_version,
    )


def _check(event: EdgeEvent, device: DeviceIdentity) -> ErrorCode | None:
    if event.device_id != device.device_id:
        return ErrorCode.DEVICE_MISMATCH
    if event.truck_id != device.truck_id:
        return ErrorCode.UNKNOWN_TRUCK
    return None


def ingest_events(
    session: Session, device: DeviceIdentity, raw_events: list[Any], now: datetime, late_after_s: float
) -> IngestOutcome:
    outcome = IngestOutcome()
    episodes: dict[tuple[str, str], None] = {}
    for raw in raw_events:
        key = raw.get("idempotency_key") if isinstance(raw, dict) else None
        key = key if isinstance(key, str) else None
        try:
            event = EdgeEvent.model_validate(raw)
        except ValidationError:
            outcome.results.append(
                IngestItemResult(
                    idempotency_key=key, status=IngestStatus.REJECTED, code=ErrorCode.VALIDATION_ERROR.value
                )
            )
            continue
        problem = _check(event, device)
        if problem is not None:
            outcome.results.append(
                IngestItemResult(idempotency_key=key, status=IngestStatus.REJECTED, code=problem.value)
            )
            continue
        if session.scalar(select(EventRow.id).where(EventRow.idempotency_key == event.idempotency_key)) is not None:
            outcome.results.append(IngestItemResult(idempotency_key=key, status=IngestStatus.DUPLICATE))
            continue
        row = _row(event, now, late_after_s)
        try:
            with session.begin_nested():
                session.add(row)
        except IntegrityError:
            outcome.results.append(IngestItemResult(idempotency_key=key, status=IngestStatus.DUPLICATE))
            continue
        outcome.results.append(IngestItemResult(idempotency_key=key, status=IngestStatus.ACCEPTED))
        if event.type in EPISODE_TYPES and event.episode_id:
            episodes[(event.device_id, event.episode_id)] = None
        else:
            outcome.records.append(row)
    outcome.alerts = [rebuild(session, device_id, episode_id, late_after_s) for device_id, episode_id in episodes]
    session.flush()
    return outcome


def record_heartbeat(session: Session, device: DeviceIdentity, beat: Heartbeat, now: datetime) -> TruckStatus | None:
    """Stores the heartbeat unless an older one arrives after a newer one; returns the status when it changed."""
    if beat.device_id != device.device_id or beat.truck_id != device.truck_id:
        raise DeviceMismatchError()
    status = session.get(TruckStatus, beat.truck_id)
    if status is not None and beat.sent_at < status.sent_at:
        return None
    if status is None:
        status = TruckStatus(truck_id=beat.truck_id)
        session.add(status)
    position = beat.position
    status.device_id, status.operator_id, status.state = beat.device_id, beat.operator_id, beat.state.value
    status.calibration, status.face_visible = beat.calibration.value, beat.face_visible
    status.sent_at, status.received_at = beat.sent_at, now
    status.x, status.y = (None, None) if position is None else (position.x, position.y)
    status.speed_kmh = None if position is None else position.speed_kmh
    status.heading_deg = None if position is None else position.heading_deg
    status.zone_id, status.perclos = beat.zone_id, beat.perclos
    status.outbox_depth, status.oldest_pending_s = beat.outbox_depth, beat.oldest_pending_s
    status.config_version, status.agent_version = beat.config_version, beat.agent_version
    session.flush()
    return status
