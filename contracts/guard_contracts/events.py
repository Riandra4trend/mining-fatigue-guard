"""Messages from a cab to the central API: events (through the outbox) and heartbeats (latest only).

Events carry metrics and a short signal trace, never video. ``idempotency_key`` is generated once when the event is
committed to the outbox and reused on every retry, so the central API stores each event once however often the
pit network forces a resend.
"""

from __future__ import annotations

from datetime import datetime
from enum import StrEnum
from typing import Self

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, model_validator

from .enums import CalibrationStatus, EventKind, EventType, OperatorState, Severity

MAX_BATCH = 50
MAX_SNAPSHOT_BASE64 = 80_000
MAX_TRACE_POINTS = 120
EPISODE_TYPES = frozenset({EventType.EPISODE_OPENED, EventType.EPISODE_UPDATED, EventType.EPISODE_CLEARED})


class Position(BaseModel):
    model_config = ConfigDict(frozen=True)

    lat: float = Field(ge=-90, le=90)
    lon: float = Field(ge=-180, le=180)
    x: float
    y: float
    accuracy_m: float = Field(ge=0)
    speed_kmh: float = Field(ge=0, le=200)
    heading_deg: float = Field(ge=0, lt=360)


class SignalTrace(BaseModel):
    """Signals sampled around an event so a supervisor can judge an eye closure without any video."""

    model_config = ConfigDict(frozen=True)

    hz: float = Field(gt=0, le=30)
    start_offset_s: float = Field(le=0, description="Offset of the first sample from occurred_at")
    offsets_s: list[float] = Field(default=[], max_length=MAX_TRACE_POINTS, description="Each sample's offset")
    closure: list[float | None] = Field(max_length=MAX_TRACE_POINTS)
    pitch_deg: list[float | None] = Field(max_length=MAX_TRACE_POINTS)
    yaw_deg: list[float | None] = Field(max_length=MAX_TRACE_POINTS)


class Snapshot(BaseModel):
    model_config = ConfigDict(frozen=True)

    jpeg_base64: str = Field(max_length=MAX_SNAPSHOT_BASE64)
    width: int = Field(gt=0, le=640)
    height: int = Field(gt=0, le=480)
    blurred: bool


class EdgeEvent(BaseModel):
    model_config = ConfigDict(frozen=True)

    idempotency_key: str = Field(min_length=8, max_length=80, pattern=r"^[A-Za-z0-9._:-]+$")
    device_id: str = Field(min_length=1, max_length=40)
    truck_id: str = Field(min_length=1, max_length=40)
    operator_id: str | None = Field(default=None, max_length=40)
    sequence: int = Field(ge=0)
    type: EventType
    kind: EventKind
    severity: Severity
    episode_id: str | None = Field(default=None, max_length=80)
    occurrences: int = Field(default=1, ge=1, le=10_000)
    causes: list[EventKind] = []
    occurred_at: AwareDatetime
    position: Position | None = None
    zone_id: str | None = None
    metrics: dict[str, float] = {}
    trace: SignalTrace | None = None
    snapshot: Snapshot | None = None
    config_version: int = Field(ge=0)
    agent_version: str = Field(max_length=40)

    @model_validator(mode="after")
    def _episode_has_id(self) -> Self:
        if self.type in EPISODE_TYPES and not self.episode_id:
            raise ValueError("episode events need an episode_id")
        return self


class IngestStatus(StrEnum):
    ACCEPTED = "accepted"
    DUPLICATE = "duplicate"
    REJECTED = "rejected"


class IngestItemResult(BaseModel):
    idempotency_key: str | None
    status: IngestStatus
    code: str | None = None


class IngestResponse(BaseModel):
    results: list[IngestItemResult]


class Heartbeat(BaseModel):
    model_config = ConfigDict(frozen=True)

    device_id: str = Field(min_length=1, max_length=40)
    truck_id: str = Field(min_length=1, max_length=40)
    operator_id: str | None = Field(default=None, max_length=40)
    sent_at: AwareDatetime
    state: OperatorState
    calibration: CalibrationStatus
    face_visible: bool
    position: Position | None = None
    zone_id: str | None = None
    perclos: float | None = Field(default=None, ge=0, le=1)
    outbox_depth: int = Field(ge=0)
    oldest_pending_s: float | None = Field(default=None, ge=0)
    config_version: int = Field(ge=0)
    agent_version: str = Field(max_length=40)
    uptime_s: float = Field(ge=0)


def utc_iso(moment: datetime) -> str:
    return moment.isoformat(timespec="milliseconds")
