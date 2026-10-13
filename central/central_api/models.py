"""Tables: the fleet roster, credentials, raw events, one alert per episode, acknowledgements, config versions."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from sqlalchemy import JSON, Boolean, Float, ForeignKey, Index, Integer, LargeBinary, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from .db import Base, UTCDateTime


class Truck(Base):
    __tablename__ = "trucks"

    id: Mapped[str] = mapped_column(String(40), primary_key=True)
    model: Mapped[str] = mapped_column(String(80))


class Operator(Base):
    __tablename__ = "operators"

    id: Mapped[str] = mapped_column(String(40), primary_key=True)
    display_name: Mapped[str] = mapped_column(String(80))
    crew: Mapped[str] = mapped_column(String(40))


class Device(Base):
    __tablename__ = "devices"

    id: Mapped[str] = mapped_column(String(40), primary_key=True)
    truck_id: Mapped[str] = mapped_column(ForeignKey("trucks.id"))
    token_sha256: Mapped[str] = mapped_column(String(64), unique=True)
    active: Mapped[bool] = mapped_column(Boolean, default=True)


class Supervisor(Base):
    __tablename__ = "supervisors"

    id: Mapped[str] = mapped_column(String(40), primary_key=True)
    display_name: Mapped[str] = mapped_column(String(80))
    token_sha256: Mapped[str] = mapped_column(String(64), unique=True)


class TruckStatus(Base):
    """The latest heartbeat per truck. Only the latest one matters, so heartbeats are not stored as history."""

    __tablename__ = "truck_status"

    truck_id: Mapped[str] = mapped_column(ForeignKey("trucks.id"), primary_key=True)
    device_id: Mapped[str] = mapped_column(String(40))
    operator_id: Mapped[str | None] = mapped_column(String(40))
    state: Mapped[str] = mapped_column(String(20))
    calibration: Mapped[str] = mapped_column(String(20))
    face_visible: Mapped[bool] = mapped_column(Boolean)
    sent_at: Mapped[datetime] = mapped_column(UTCDateTime)
    received_at: Mapped[datetime] = mapped_column(UTCDateTime)
    x: Mapped[float | None] = mapped_column(Float)
    y: Mapped[float | None] = mapped_column(Float)
    speed_kmh: Mapped[float | None] = mapped_column(Float)
    heading_deg: Mapped[float | None] = mapped_column(Float)
    zone_id: Mapped[str | None] = mapped_column(String(40))
    perclos: Mapped[float | None] = mapped_column(Float)
    outbox_depth: Mapped[int] = mapped_column(Integer)
    oldest_pending_s: Mapped[float | None] = mapped_column(Float)
    config_version: Mapped[int] = mapped_column(Integer)
    agent_version: Mapped[str] = mapped_column(String(40))


class EventRow(Base):
    __tablename__ = "events"
    __table_args__ = (
        Index("events_episode", "device_id", "episode_id"),
        Index("events_occurred", "occurred_at"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    idempotency_key: Mapped[str] = mapped_column(String(80), unique=True)
    device_id: Mapped[str] = mapped_column(String(40))
    truck_id: Mapped[str] = mapped_column(String(40))
    operator_id: Mapped[str | None] = mapped_column(String(40))
    sequence: Mapped[int] = mapped_column(Integer)
    type: Mapped[str] = mapped_column(String(30))
    kind: Mapped[str] = mapped_column(String(40))
    severity: Mapped[str] = mapped_column(String(20))
    episode_id: Mapped[str | None] = mapped_column(String(80))
    occurrences: Mapped[int] = mapped_column(Integer, default=1)
    causes: Mapped[list[str]] = mapped_column(JSON, default=list)
    occurred_at: Mapped[datetime] = mapped_column(UTCDateTime)
    received_at: Mapped[datetime] = mapped_column(UTCDateTime)
    late: Mapped[bool] = mapped_column(Boolean, default=False)
    x: Mapped[float | None] = mapped_column(Float)
    y: Mapped[float | None] = mapped_column(Float)
    speed_kmh: Mapped[float | None] = mapped_column(Float)
    zone_id: Mapped[str | None] = mapped_column(String(40))
    metrics: Mapped[dict[str, float]] = mapped_column(JSON, default=dict)
    trace: Mapped[dict[str, Any] | None] = mapped_column(JSON)
    snapshot_jpeg: Mapped[bytes | None] = mapped_column(LargeBinary)
    snapshot_blurred: Mapped[bool | None] = mapped_column(Boolean)
    config_version: Mapped[int] = mapped_column(Integer)
    agent_version: Mapped[str] = mapped_column(String(40))


class Alert(Base):
    """One per episode, rebuilt from that episode's events, so arrival order and retries cannot change it."""

    __tablename__ = "alerts"
    __table_args__ = (UniqueConstraint("device_id", "episode_id"), Index("alerts_opened", "opened_at"))

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    device_id: Mapped[str] = mapped_column(String(40))
    episode_id: Mapped[str] = mapped_column(String(80))
    truck_id: Mapped[str] = mapped_column(String(40))
    operator_id: Mapped[str | None] = mapped_column(String(40))
    kind: Mapped[str] = mapped_column(String(40))
    severity: Mapped[str] = mapped_column(String(20))
    requires_ack: Mapped[bool] = mapped_column(Boolean)
    causes: Mapped[list[str]] = mapped_column(JSON, default=list)
    opened_at: Mapped[datetime] = mapped_column(UTCDateTime)
    last_event_at: Mapped[datetime] = mapped_column(UTCDateTime)
    first_received_at: Mapped[datetime] = mapped_column(UTCDateTime)
    cleared_at: Mapped[datetime | None] = mapped_column(UTCDateTime)
    occurrences: Mapped[int] = mapped_column(Integer)
    late: Mapped[bool] = mapped_column(Boolean, default=False)
    zone_id: Mapped[str | None] = mapped_column(String(40))
    x: Mapped[float | None] = mapped_column(Float)
    y: Mapped[float | None] = mapped_column(Float)
    speed_kmh: Mapped[float | None] = mapped_column(Float)
    metrics: Mapped[dict[str, float]] = mapped_column(JSON, default=dict)
    trace: Mapped[dict[str, Any] | None] = mapped_column(JSON)
    snapshot_event_id: Mapped[int | None] = mapped_column(Integer)
    acknowledged_at: Mapped[datetime | None] = mapped_column(UTCDateTime)
    acknowledged_by: Mapped[str | None] = mapped_column(String(80))
    ack_action: Mapped[str | None] = mapped_column(String(30))
    ack_note: Mapped[str | None] = mapped_column(Text)
    ack_severity: Mapped[str | None] = mapped_column(String(20))
    ack_occurrences: Mapped[int | None] = mapped_column(Integer)
    realarmed: Mapped[bool] = mapped_column(Boolean, default=False)


class Acknowledgement(Base):
    __tablename__ = "acknowledgements"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    alert_id: Mapped[int] = mapped_column(ForeignKey("alerts.id"))
    supervisor_id: Mapped[str] = mapped_column(String(40))
    supervisor_name: Mapped[str] = mapped_column(String(80))
    action: Mapped[str] = mapped_column(String(30))
    note: Mapped[str | None] = mapped_column(Text)
    at: Mapped[datetime] = mapped_column(UTCDateTime)
    severity: Mapped[str] = mapped_column(String(20))
    occurrences: Mapped[int] = mapped_column(Integer)


class Shelf(Base):
    """One alarm point (a truck and an alarm kind) shelved by a supervisor for a limited time (ANSI/ISA-18.2).

    While a shelf is active, alerts of that point stay out of the queue; they are still stored and listed as shelved.
    A shelf ends when its time runs out or a supervisor unshelves it, and both endings are kept for the record.
    """

    __tablename__ = "shelves"
    __table_args__ = (Index("shelves_point", "truck_id", "kind"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    truck_id: Mapped[str] = mapped_column(String(40))
    kind: Mapped[str] = mapped_column(String(40))
    reason: Mapped[str] = mapped_column(Text)
    shelved_by: Mapped[str] = mapped_column(String(80))
    shelved_at: Mapped[datetime] = mapped_column(UTCDateTime)
    until: Mapped[datetime] = mapped_column(UTCDateTime)
    ended_at: Mapped[datetime | None] = mapped_column(UTCDateTime)
    ended_by: Mapped[str | None] = mapped_column(String(80))
    expiry_announced: Mapped[bool] = mapped_column(Boolean, default=False)


class ConfigVersion(Base):
    __tablename__ = "config_versions"

    version: Mapped[int] = mapped_column(Integer, primary_key=True)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime)
    created_by: Mapped[str] = mapped_column(String(80))
    document: Mapped[dict[str, Any]] = mapped_column(JSON)
