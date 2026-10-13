"""Turns rows into response shapes that more than one router needs."""

from __future__ import annotations

import base64

from sqlalchemy import select
from sqlalchemy.orm import Session

from guard_contracts.catalog import spec
from guard_contracts.enums import EventKind

from ..models import Acknowledgement, Alert, EventRow
from ..schemas import AckOut, AlertDetailOut, AlertOut, EventOut, SnapshotOut
from ..services.alerts import alert_state
from ..services.shelving import ShelfIndex, shelved_until


def event_out(row: EventRow) -> EventOut:
    return EventOut(
        id=row.id,
        truck_id=row.truck_id,
        operator_id=row.operator_id,
        type=row.type,
        kind=row.kind,
        severity=row.severity,
        episode_id=row.episode_id,
        occurrences=row.occurrences,
        occurred_at=row.occurred_at,
        received_at=row.received_at,
        late=row.late,
        zone_id=row.zone_id,
        x=row.x,
        y=row.y,
        speed_kmh=row.speed_kmh,
        metrics=row.metrics,
        has_snapshot=row.snapshot_jpeg is not None,
    )


def to_out(alert: Alert, names: dict[str, str], shelves: ShelfIndex) -> AlertOut:
    return AlertOut(
        id=alert.id,
        truck_id=alert.truck_id,
        operator_id=alert.operator_id,
        operator_name=names.get(alert.operator_id or ""),
        kind=alert.kind,
        severity=alert.severity,
        state=alert_state(alert),
        requires_ack=alert.requires_ack,
        causes=alert.causes,
        opened_at=alert.opened_at,
        last_event_at=alert.last_event_at,
        cleared_at=alert.cleared_at,
        occurrences=alert.occurrences,
        late=alert.late,
        delay_s=round((alert.first_received_at - alert.opened_at).total_seconds(), 1),
        zone_id=alert.zone_id,
        x=alert.x,
        y=alert.y,
        speed_kmh=alert.speed_kmh,
        metrics=alert.metrics,
        acknowledged_at=alert.acknowledged_at,
        acknowledged_by=alert.acknowledged_by,
        ack_action=alert.ack_action,
        ack_note=alert.ack_note,
        realarmed=alert.realarmed,
        shelvable=alert.requires_ack and spec(EventKind(alert.kind)).shelvable,
        shelved_until=shelved_until(alert, shelves),
    )


def alert_detail(session: Session, alert: Alert, names: dict[str, str], shelves: ShelfIndex) -> AlertDetailOut:
    events = session.scalars(
        select(EventRow)
        .where(EventRow.device_id == alert.device_id, EventRow.episode_id == alert.episode_id)
        .order_by(EventRow.sequence)
    ).all()
    acks = session.scalars(
        select(Acknowledgement).where(Acknowledgement.alert_id == alert.id).order_by(Acknowledgement.at)
    ).all()
    snapshot_row = session.get(EventRow, alert.snapshot_event_id) if alert.snapshot_event_id is not None else None
    snapshot = None
    if snapshot_row is not None and snapshot_row.snapshot_jpeg is not None:
        snapshot = SnapshotOut(
            jpeg_base64=base64.b64encode(snapshot_row.snapshot_jpeg).decode("ascii"),
            blurred=bool(snapshot_row.snapshot_blurred),
        )
    return AlertDetailOut(
        **to_out(alert, names, shelves).model_dump(),
        trace=alert.trace,
        events=[event_out(row) for row in events],
        acknowledgements=[
            AckOut(
                supervisor_name=ack.supervisor_name,
                action=ack.action,
                note=ack.note,
                at=ack.at,
                severity=ack.severity,
                occurrences=ack.occurrences,
            )
            for ack in acks
        ],
        snapshot=snapshot,
    )
