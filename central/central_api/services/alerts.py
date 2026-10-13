"""Alerts: one per episode, the alarm queue order and the acknowledgement workflow.

An alert is rebuilt from all events of its episode every time one arrives, ordered by the cab's sequence numbers, so
a retried, duplicated or out-of-order event cannot change the result. Its signal trace is the one sent with the latest
escalation, the moment that mattered, rather than the calm trace sent when the episode cleared. Following
ANSI/ISA-18.2, an acknowledged alert that later escalates (a higher priority, or another occurrence) needs a new
acknowledgement; the earlier ones stay in the history.
"""

from __future__ import annotations

from collections.abc import Sequence
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from guard_contracts.catalog import spec
from guard_contracts.enums import SEVERITY_RANK, EventKind, EventType, Severity

from ..auth import SupervisorIdentity
from ..errors import AlreadyAcknowledgedError, NotAcknowledgeableError, NotFoundError
from ..models import Acknowledgement, Alert, EventRow
from ..schemas import AckIn, AlertState
from .shelving import ShelfIndex, shelved_until


def alert_state(alert: Alert) -> AlertState:
    if not alert.requires_ack:
        return AlertState.ADVISORY
    acknowledged, cleared = alert.acknowledged_at is not None, alert.cleared_at is not None
    if acknowledged:
        return AlertState.CLOSED if cleared else AlertState.ACTIVE_ACKNOWLEDGED
    return AlertState.CLEARED_UNACKNOWLEDGED if cleared else AlertState.ACTIVE_UNACKNOWLEDGED


PEAK_PREFIX = "peak_"


def merged_metrics(events: list[EventRow], latest_active: EventRow) -> dict[str, float]:
    """The latest active reading, with every ``peak_`` value raised to the highest any event of the episode sent."""
    merged = dict(latest_active.metrics)
    for event in events:
        for key, value in event.metrics.items():
            if key.startswith(PEAK_PREFIX) and value > merged.get(key, float("-inf")):
                merged[key] = value
    return merged


def _rank(severity: str | None) -> int:
    return 0 if severity is None else SEVERITY_RANK[Severity(severity)]


def rebuild(session: Session, device_id: str, episode_id: str, late_after_s: float) -> Alert:
    events = list(
        session.scalars(
            select(EventRow)
            .where(EventRow.device_id == device_id, EventRow.episode_id == episode_id)
            .order_by(EventRow.sequence)
        )
    )
    first, latest = events[0], events[-1]
    alert = session.scalar(select(Alert).where(Alert.device_id == device_id, Alert.episode_id == episode_id))
    if alert is None:
        alert = Alert(device_id=device_id, episode_id=episode_id, realarmed=False)
        session.add(alert)
    kind_spec = spec(EventKind(latest.kind))
    active = [event for event in events if event.type != EventType.EPISODE_CLEARED] or events
    alert.truck_id, alert.operator_id = first.truck_id, first.operator_id
    alert.kind, alert.severity, alert.requires_ack = latest.kind, kind_spec.severity.value, kind_spec.requires_ack
    alert.causes = list(dict.fromkeys(cause for event in events for cause in event.causes))
    alert.opened_at = min(event.occurred_at for event in events)
    alert.last_event_at = max(event.occurred_at for event in events)
    alert.first_received_at = min(event.received_at for event in events)
    alert.cleared_at = latest.occurred_at if latest.type == EventType.EPISODE_CLEARED else None
    alert.occurrences = max(event.occurrences for event in events)
    alert.late = (alert.first_received_at - alert.opened_at).total_seconds() > late_after_s
    alert.zone_id, alert.x, alert.y, alert.speed_kmh = first.zone_id, first.x, first.y, first.speed_kmh
    alert.metrics = merged_metrics(events, active[-1])
    alert.trace = next((event.trace for event in reversed(active) if event.trace), None)
    alert.snapshot_event_id = next((event.id for event in events if event.snapshot_jpeg is not None), None)
    escalated = _rank(alert.severity) > _rank(alert.ack_severity) or alert.occurrences > (alert.ack_occurrences or 0)
    if alert.acknowledged_at is not None and escalated:
        alert.acknowledged_at = alert.acknowledged_by = alert.ack_action = alert.ack_note = None
        alert.realarmed = True
    return alert


def queue_key(alert: Alert) -> tuple[int, int, bool, float]:
    """Unacknowledged first, then priority, then fresh before late, then the longest wait first."""
    waiting = alert.acknowledged_at is None
    age_order = alert.opened_at.timestamp() if waiting else -alert.opened_at.timestamp()
    return (0 if waiting else 1, -_rank(alert.severity), alert.late, age_order)


def waiting(session: Session) -> list[Alert]:
    """Alerts that still need a response: not yet acknowledged, or acknowledged but still active."""
    rows = session.scalars(
        select(Alert).where(Alert.requires_ack, (Alert.acknowledged_at.is_(None)) | (Alert.cleared_at.is_(None)))
    )
    return list(rows)


def open_queue(session: Session, shelves: ShelfIndex) -> list[Alert]:
    return sorted((alert for alert in waiting(session) if shelved_until(alert, shelves) is None), key=queue_key)


def shelved_queue(session: Session, shelves: ShelfIndex) -> list[Alert]:
    return sorted((alert for alert in waiting(session) if shelved_until(alert, shelves) is not None), key=queue_key)


def recent(session: Session, since: datetime, limit: int) -> Sequence[Alert]:
    return session.scalars(
        select(Alert).where(Alert.opened_at >= since).order_by(Alert.opened_at.desc()).limit(limit)
    ).all()


def acknowledge(session: Session, alert_id: int, who: SupervisorIdentity, request: AckIn, now: datetime) -> Alert:
    alert = session.get(Alert, alert_id)
    if alert is None:
        raise NotFoundError()
    if not alert.requires_ack:
        raise NotAcknowledgeableError()
    if alert.acknowledged_at is not None:
        raise AlreadyAcknowledgedError()
    note = (request.note or "").strip() or None
    session.add(
        Acknowledgement(
            alert_id=alert.id,
            supervisor_id=who.supervisor_id,
            supervisor_name=who.display_name,
            action=request.action.value,
            note=note,
            at=now,
            severity=alert.severity,
            occurrences=alert.occurrences,
        )
    )
    alert.acknowledged_at, alert.acknowledged_by = now, who.display_name
    alert.ack_action, alert.ack_note = request.action.value, note
    alert.ack_severity, alert.ack_occurrences, alert.realarmed = alert.severity, alert.occurrences, False
    return alert
