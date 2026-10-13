"""Response and request shapes of the control-room API. ``docs/api.md`` describes them for humans."""

from __future__ import annotations

from datetime import datetime
from enum import StrEnum
from typing import Any, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

from guard_contracts.enums import AckAction, Connectivity

from .messages import FALSE_ALARM_NOTE_REQUIRED, SHELVE_REASON_REQUIRED

UNKNOWN_STATE = "unknown"
MIN_SHELVE_MINUTES = 15
MAX_SHELVE_MINUTES = 240
MIN_REASON_CHARS = 5


class AlertState(StrEnum):
    ACTIVE_UNACKNOWLEDGED = "active_unacknowledged"
    CLEARED_UNACKNOWLEDGED = "cleared_unacknowledged"
    ACTIVE_ACKNOWLEDGED = "active_acknowledged"
    CLOSED = "closed"
    ADVISORY = "advisory"


class AlertOut(BaseModel):
    id: int
    truck_id: str
    operator_id: str | None
    operator_name: str | None
    kind: str
    severity: str
    state: AlertState
    requires_ack: bool
    causes: list[str]
    opened_at: datetime
    last_event_at: datetime
    cleared_at: datetime | None
    occurrences: int
    late: bool
    delay_s: float
    zone_id: str | None
    x: float | None
    y: float | None
    speed_kmh: float | None
    metrics: dict[str, float]
    acknowledged_at: datetime | None
    acknowledged_by: str | None
    ack_action: str | None
    ack_note: str | None
    realarmed: bool
    shelvable: bool
    shelved_until: datetime | None


class EventOut(BaseModel):
    id: int
    truck_id: str
    operator_id: str | None
    type: str
    kind: str
    severity: str
    episode_id: str | None
    occurrences: int
    occurred_at: datetime
    received_at: datetime
    late: bool
    zone_id: str | None
    x: float | None
    y: float | None
    speed_kmh: float | None
    metrics: dict[str, float]
    has_snapshot: bool


class AckOut(BaseModel):
    supervisor_name: str
    action: str
    note: str | None
    at: datetime
    severity: str
    occurrences: int


class SnapshotOut(BaseModel):
    jpeg_base64: str
    blurred: bool


class AlertDetailOut(AlertOut):
    trace: dict[str, Any] | None
    events: list[EventOut]
    acknowledgements: list[AckOut]
    snapshot: SnapshotOut | None


class AckIn(BaseModel):
    action: AckAction
    note: str | None = Field(default=None, max_length=500)

    @model_validator(mode="after")
    def _false_alarm_needs_a_note(self) -> Self:
        if self.action == AckAction.FALSE_ALARM and not (self.note or "").strip():
            raise ValueError(FALSE_ALARM_NOTE_REQUIRED)
        return self


class TruckOut(BaseModel):
    truck_id: str
    model: str
    device_id: str | None
    operator_id: str | None
    operator_name: str | None
    connectivity: Connectivity
    state: str
    calibration: str | None
    face_visible: bool | None
    last_heartbeat_at: datetime | None
    heartbeat_age_s: float | None
    x: float | None
    y: float | None
    speed_kmh: float | None
    heading_deg: float | None
    zone_id: str | None
    perclos: float | None
    outbox_depth: int | None
    oldest_pending_s: float | None
    config_version: int | None
    agent_version: str | None
    open_alerts: int
    shelved_alerts: int
    top_severity: str | None


class SessionOut(BaseModel):
    supervisor_id: str
    display_name: str
    site_name: str
    version: str


class ConfigOut(BaseModel):
    version: int
    created_at: datetime
    created_by: str
    document: dict[str, Any]
    trucks_on_version: int
    trucks_reporting: int


class ShelveIn(BaseModel):
    """Shelving is time-limited by design: at most four hours, and the reason is required."""

    model_config = ConfigDict(extra="forbid")

    minutes: int = Field(ge=MIN_SHELVE_MINUTES, le=MAX_SHELVE_MINUTES)
    reason: str = Field(max_length=300)

    @model_validator(mode="after")
    def _reason_given(self) -> Self:
        if len(self.reason.strip()) < MIN_REASON_CHARS:
            raise ValueError(SHELVE_REASON_REQUIRED)
        return self


class ShelfOut(BaseModel):
    id: int
    truck_id: str
    kind: str
    reason: str
    shelved_by: str
    shelved_at: datetime
    until: datetime
    ended_at: datetime | None
    ended_by: str | None
    active: bool
    hidden_alerts: int
