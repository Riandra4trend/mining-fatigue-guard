"""Fleet status from heartbeats. A truck that stops reporting is shown as unknown, never as normal.

Open alarms count what still waits for a response; alarms hidden by a shelf are counted apart, so a shelved
nuisance alarm neither inflates the count nor disappears without trace.
"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from guard_contracts.enums import SEVERITY_RANK, Connectivity, Severity

from ..models import Alert, Device, Operator, Truck, TruckStatus
from ..schemas import UNKNOWN_STATE, TruckOut
from .shelving import ShelfIndex, shelf_index


def connectivity(received_at: datetime | None, now: datetime, online_s: float, delayed_s: float) -> Connectivity:
    if received_at is None:
        return Connectivity.OFFLINE
    age = (now - received_at).total_seconds()
    if age <= online_s:
        return Connectivity.ONLINE
    return Connectivity.DELAYED if age <= delayed_s else Connectivity.OFFLINE


def operator_names(session: Session) -> dict[str, str]:
    return {operator.id: operator.display_name for operator in session.scalars(select(Operator))}


def _open_alerts(session: Session, shelves: ShelfIndex) -> tuple[dict[str, list[str]], dict[str, int]]:
    """Per truck, the severities of unacknowledged alerts in the queue, and how many more are shelved."""
    rows = session.execute(
        select(Alert.truck_id, Alert.kind, Alert.severity).where(Alert.requires_ack, Alert.acknowledged_at.is_(None))
    )
    severities: dict[str, list[str]] = {}
    shelved: dict[str, int] = {}
    for truck_id, kind, severity in rows:
        if (truck_id, kind) in shelves:
            shelved[truck_id] = shelved.get(truck_id, 0) + 1
        else:
            severities.setdefault(truck_id, []).append(severity)
    return severities, shelved


def truck_out(
    truck: Truck,
    status: TruckStatus | None,
    device_id: str | None,
    names: dict[str, str],
    open_alerts: list[str],
    shelved: int,
    now: datetime,
    online_s: float,
    delayed_s: float,
) -> TruckOut:
    link = connectivity(None if status is None else status.received_at, now, online_s, delayed_s)
    top = max(open_alerts, key=lambda severity: SEVERITY_RANK[Severity(severity)], default=None)
    if status is None:
        return TruckOut(
            truck_id=truck.id,
            model=truck.model,
            device_id=device_id,
            operator_id=None,
            operator_name=None,
            connectivity=link,
            state=UNKNOWN_STATE,
            calibration=None,
            face_visible=None,
            last_heartbeat_at=None,
            heartbeat_age_s=None,
            x=None,
            y=None,
            speed_kmh=None,
            heading_deg=None,
            zone_id=None,
            perclos=None,
            outbox_depth=None,
            oldest_pending_s=None,
            config_version=None,
            agent_version=None,
            open_alerts=len(open_alerts),
            shelved_alerts=shelved,
            top_severity=top,
        )
    return TruckOut(
        truck_id=truck.id,
        model=truck.model,
        device_id=device_id,
        operator_id=status.operator_id,
        operator_name=names.get(status.operator_id or ""),
        connectivity=link,
        state=UNKNOWN_STATE if link == Connectivity.OFFLINE else status.state,
        calibration=status.calibration,
        face_visible=status.face_visible,
        last_heartbeat_at=status.received_at,
        heartbeat_age_s=round((now - status.received_at).total_seconds(), 1),
        x=status.x,
        y=status.y,
        speed_kmh=status.speed_kmh,
        heading_deg=status.heading_deg,
        zone_id=status.zone_id,
        perclos=status.perclos,
        outbox_depth=status.outbox_depth,
        oldest_pending_s=status.oldest_pending_s,
        config_version=status.config_version,
        agent_version=status.agent_version,
        open_alerts=len(open_alerts),
        shelved_alerts=shelved,
        top_severity=top,
    )


def list_trucks(session: Session, now: datetime, online_s: float, delayed_s: float) -> list[TruckOut]:
    statuses = {status.truck_id: status for status in session.scalars(select(TruckStatus))}
    devices = {device.truck_id: device.id for device in session.scalars(select(Device))}
    names, (alerts, shelved) = operator_names(session), _open_alerts(session, shelf_index(session, now))
    return [
        truck_out(
            truck,
            statuses.get(truck.id),
            devices.get(truck.id),
            names,
            alerts.get(truck.id, []),
            shelved.get(truck.id, 0),
            now,
            online_s,
            delayed_s,
        )
        for truck in session.scalars(select(Truck).order_by(Truck.id))
    ]


def one_truck(session: Session, truck_id: str, now: datetime, online_s: float, delayed_s: float) -> TruckOut | None:
    truck = session.get(Truck, truck_id)
    if truck is None:
        return None
    device_id = session.scalar(select(Device.id).where(Device.truck_id == truck_id))
    alerts, shelved = _open_alerts(session, shelf_index(session, now))
    return truck_out(
        truck,
        session.get(TruckStatus, truck_id),
        device_id,
        operator_names(session),
        alerts.get(truck_id, []),
        shelved.get(truck_id, 0),
        now,
        online_s,
        delayed_s,
    )
