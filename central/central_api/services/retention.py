"""Retention: snapshots go first (days), events and finished alerts later (months). See ``docs/privacy.md``.

An alert that still waits for a response keeps its events whatever their age, because the alert is rebuilt from
them and a supervisor must still be able to see what happened. Ended shelves are kept as long as events.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta

from sqlalchemy import delete, func, select, tuple_, update
from sqlalchemy.orm import Session

from ..models import Acknowledgement, Alert, EventRow, Shelf


@dataclass(frozen=True, slots=True)
class PurgeReport:
    snapshots_removed: int
    events_deleted: int
    alerts_deleted: int


def _count(result: object) -> int:
    return int(getattr(result, "rowcount", 0) or 0)


def purge(session: Session, now: datetime, snapshot_days: int, event_days: int) -> PurgeReport:
    snapshot_cutoff, event_cutoff = now - timedelta(days=snapshot_days), now - timedelta(days=event_days)
    snapshots = session.execute(
        update(EventRow)
        .where(EventRow.occurred_at < snapshot_cutoff, EventRow.snapshot_jpeg.is_not(None))
        .values(snapshot_jpeg=None)
    )
    finished = Alert.requires_ack.is_(False) | (Alert.acknowledged_at.is_not(None) & Alert.cleared_at.is_not(None))
    alert_ids = list(session.scalars(select(Alert.id).where(Alert.last_event_at < event_cutoff, finished)))
    session.execute(delete(Acknowledgement).where(Acknowledgement.alert_id.in_(alert_ids)))
    alerts = session.execute(delete(Alert).where(Alert.id.in_(alert_ids)))
    kept = select(Alert.device_id, Alert.episode_id)
    events = session.execute(
        delete(EventRow).where(
            EventRow.occurred_at < event_cutoff,
            EventRow.episode_id.is_(None) | tuple_(EventRow.device_id, EventRow.episode_id).not_in(kept),
        )
    )
    session.execute(delete(Shelf).where(func.coalesce(Shelf.ended_at, Shelf.until) < event_cutoff))
    return PurgeReport(
        snapshots_removed=_count(snapshots), events_deleted=_count(events), alerts_deleted=_count(alerts)
    )
