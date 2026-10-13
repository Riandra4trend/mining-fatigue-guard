"""Copy shown on the cab: the debug viewer and the terminal. Kept in one place, as the standard asks."""

from __future__ import annotations

from guard_contracts.enums import EventKind, OperatorState

PRODUCT = "Fatigue Guard"
VIEWER_TITLE = "Fatigue Guard - cab debug viewer"
SYNTHETIC_SOURCE = "Synthetic landmark stream"
CAMERA_SOURCE = "Camera"
NO_FACE = "No face detected"
PHONE = "Phone"

STATE_LABEL: dict[OperatorState, str] = {
    OperatorState.CALIBRATING: "CALIBRATING",
    OperatorState.NORMAL: "NORMAL",
    OperatorState.CAUTION: "CAUTION",
    OperatorState.ALARM: "ALARM",
}

KIND_LABEL: dict[EventKind, str] = {
    EventKind.MICROSLEEP: "Microsleep",
    EventKind.HEAD_NOD: "Head nod",
    EventKind.EYES_OFF_ROAD: "Eyes off road",
    EventKind.PHONE_USE: "Phone in use",
    EventKind.PERCLOS_HIGH: "High PERCLOS",
    EventKind.SLOW_BLINKS: "Slow blinks",
    EventKind.FREQUENT_YAWNING: "Frequent yawning",
    EventKind.FACE_NOT_VISIBLE: "Face not visible",
    EventKind.OVERSPEED: "Overspeed",
    EventKind.NO_STOP_ZONE_STOP: "Stopped in no-stop zone",
    EventKind.HARSH_BRAKING: "Harsh braking",
    EventKind.HARSH_ACCELERATION: "Harsh acceleration",
    EventKind.CALIBRATION_SUSPECT: "Calibration suspect",
}

METRIC_EAR = "Eye aspect ratio"
METRIC_BASELINE = "baseline"
METRIC_CLOSURE = "Eye closure"
METRIC_PERCLOS = "PERCLOS (60 s)"
METRIC_BLINKS = "Blinks per minute"
METRIC_SLOW_BLINKS = "Slow blinks (60 s)"
METRIC_YAWNS = "Yawns (10 min)"
METRIC_HEAD = "Head pitch / yaw"
METRIC_SPEED = "Speed"
METRIC_ZONE = "Zone"
METRIC_OUTBOX = "Outbox"
ACTIVE_CONDITIONS = "Active conditions"
NONE_ACTIVE = "None"
CLOSURE_TRACE = "Eye closure, last 10 s"
NOT_AVAILABLE = "-"
UNIT_KMH = "km/h"
UNIT_DEG = "deg"
OUTSIDE_ZONES = "Haul road"
