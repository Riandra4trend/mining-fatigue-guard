"""Shelving (ANSI/ISA-18.2): a supervisor takes a nuisance alarm out of the queue for a limited time, with a reason.

A shelf covers an alarm point, one truck and one alarm kind, because the usual cause is equipment on that truck: a
misaligned camera raising "eyes off road", a lens covered in dust raising "operator not visible". Only kinds the
catalogue marks shelvable qualify; a microsleep never does. Shelving is time-limited (at most four hours) and ends by
itself; the expiry is announced to the dashboards so the alarms come back without anyone having to remember. The cab
alarm is never affected: shelving only changes what the control-room queue shows.
"""

from __future__ import annotations

from collections import Counter
from datetime import datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from guard_contracts.catalog import spec
from guard_contracts.enums import EventKind

from ..auth import SupervisorIdentity
from ..errors import AlreadyShelvedError, NotFoundError, NotShelvableError, ShelfEndedError
from ..models import Alert, Shelf
from ..schemas import ShelfOut, ShelveIn

Point = tuple[str, str]
ShelfIndex = dict[Point, datetime]


def is_active(shelf: Shelf, now: datetime) -> bool:
    return shelf.ended_at is None and shelf.until > now


def active_shelves(session: Session, now: datetime) -> list[Shelf]:
    rows = session.scalars(select(Shelf).where(Shelf.ended_at.is_(None), Shelf.until > now).order_by(Shelf.until))
    return list(rows)


def shelf_index(session: Session, now: datetime) -> ShelfIndex:
    """Shelved points and when each shelf runs out; the latest one wins if a point was shelved twice."""
    index: ShelfIndex = {}
    for shelf in active_shelves(session, now):
        point = (shelf.truck_id, shelf.kind)
        index[point] = max(shelf.until, index.get(point, shelf.until))
    return index


def shelved_until(alert: Alert, index: ShelfIndex) -> datetime | None:
    return index.get((alert.truck_id, alert.kind))


def open_alerts_of(session: Session, point: Point) -> list[Alert]:
    """Alerts of one point still waiting for a response: these leave the queue or come back with the shelf."""
    rows = session.scalars(
        select(Alert).where(
            Alert.truck_id == point[0],
            Alert.kind == point[1],
            Alert.requires_ack,
            (Alert.acknowledged_at.is_(None)) | (Alert.cleared_at.is_(None)),
        )
    )
    return list(rows)


def shelve(session: Session, alert_id: int, who: SupervisorIdentity, request: ShelveIn, now: datetime) -> Shelf:
    alert = session.get(Alert, alert_id)
    if alert is None:
        raise NotFoundError()
    if not alert.requires_ack or not spec(EventKind(alert.kind)).shelvable:
        raise NotShelvableError()
    if (alert.truck_id, alert.kind) in shelf_index(session, now):
        raise AlreadyShelvedError()
    shelf = Shelf(
        truck_id=alert.truck_id,
        kind=alert.kind,
        reason=request.reason.strip(),
        shelved_by=who.display_name,
        shelved_at=now,
        until=now + timedelta(minutes=request.minutes),
        expiry_announced=False,
    )
    session.add(shelf)
    session.flush()
    return shelf


def unshelve(session: Session, shelf_id: int, who: SupervisorIdentity, now: datetime) -> Shelf:
    shelf = session.get(Shelf, shelf_id)
    if shelf is None:
        raise NotFoundError()
    if not is_active(shelf, now):
        raise ShelfEndedError()
    shelf.ended_at, shelf.ended_by, shelf.expiry_announced = now, who.display_name, True
    session.flush()
    return shelf


def expired_unannounced(session: Session, now: datetime) -> list[Shelf]:
    """Shelves whose time ran out since the last check; each one is returned once."""
    rows = list(
        session.scalars(
            select(Shelf).where(Shelf.ended_at.is_(None), Shelf.until <= now, Shelf.expiry_announced.is_(False))
        )
    )
    for shelf in rows:
        shelf.expiry_announced = True
    session.flush()
    return rows


def shelf_out(shelf: Shelf, now: datetime, hidden: int) -> ShelfOut:
    return ShelfOut(
        id=shelf.id,
        truck_id=shelf.truck_id,
        kind=shelf.kind,
        reason=shelf.reason,
        shelved_by=shelf.shelved_by,
        shelved_at=shelf.shelved_at,
        until=shelf.until,
        ended_at=shelf.ended_at,
        ended_by=shelf.ended_by,
        active=is_active(shelf, now),
        hidden_alerts=hidden,
    )


def list_shelves(session: Session, now: datetime) -> list[ShelfOut]:
    shelves = active_shelves(session, now)
    hidden = Counter(
        (alert.truck_id, alert.kind)
        for shelf in shelves
        for alert in open_alerts_of(session, (shelf.truck_id, shelf.kind))
    )
    return [shelf_out(shelf, now, hidden[(shelf.truck_id, shelf.kind)]) for shelf in shelves]
