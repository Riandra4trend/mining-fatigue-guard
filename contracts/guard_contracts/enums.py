"""Domain keys shared by the edge agent, the central API and the dashboard (``dashboard/src/shared``)."""

from __future__ import annotations

from enum import IntEnum, StrEnum


class Severity(StrEnum):
    CRITICAL = "critical"
    WARNING = "warning"
    INFO = "info"


SEVERITY_RANK: dict[Severity, int] = {Severity.CRITICAL: 3, Severity.WARNING: 2, Severity.INFO: 1}


class AlarmLevel(IntEnum):
    """The in-cab operator state machine levels, ordered so ``max`` picks the most urgent."""

    NORMAL = 0
    CAUTION = 1
    ALARM = 2


class OperatorState(StrEnum):
    CALIBRATING = "calibrating"
    NORMAL = "normal"
    CAUTION = "caution"
    ALARM = "alarm"


LEVEL_STATE: dict[AlarmLevel, OperatorState] = {
    AlarmLevel.NORMAL: OperatorState.NORMAL,
    AlarmLevel.CAUTION: OperatorState.CAUTION,
    AlarmLevel.ALARM: OperatorState.ALARM,
}


class EventKind(StrEnum):
    MICROSLEEP = "microsleep"
    HEAD_NOD = "head_nod"
    EYES_OFF_ROAD = "eyes_off_road"
    PHONE_USE = "phone_use"
    PERCLOS_HIGH = "perclos_high"
    SLOW_BLINKS = "slow_blinks"
    FREQUENT_YAWNING = "frequent_yawning"
    FACE_NOT_VISIBLE = "face_not_visible"
    OVERSPEED = "overspeed"
    NO_STOP_ZONE_STOP = "no_stop_zone_stop"
    HARSH_BRAKING = "harsh_braking"
    HARSH_ACCELERATION = "harsh_acceleration"
    CALIBRATION_SUSPECT = "calibration_suspect"


class EventType(StrEnum):
    """``episode_*`` events build one alert per episode; a ``record`` is a one-off fact kept for review."""

    EPISODE_OPENED = "episode_opened"
    EPISODE_UPDATED = "episode_updated"
    EPISODE_CLEARED = "episode_cleared"
    RECORD = "record"


class AckAction(StrEnum):
    RADIO_CALL = "radio_call"
    STOP_TRUCK = "stop_truck"
    OPERATOR_SWAP = "operator_swap"
    FALSE_ALARM = "false_alarm"


class SnapshotPolicy(StrEnum):
    """``off`` sends no image; ``blurred`` sends a downscaled, face-blurred one; ``evidence`` skips the blur."""

    OFF = "off"
    BLURRED = "blurred"
    EVIDENCE = "evidence"


class Connectivity(StrEnum):
    ONLINE = "online"
    DELAYED = "delayed"
    OFFLINE = "offline"


class CalibrationStatus(StrEnum):
    PENDING = "pending"
    CALIBRATED = "calibrated"
    SUSPECT = "suspect"


class ShiftName(StrEnum):
    DAY = "day"
    NIGHT = "night"


class ZoneKind(StrEnum):
    RAMP = "ramp"
    CRUSHER = "crusher"
    WORKSHOP = "workshop"
    INTERSECTION = "intersection"
    LOADING = "loading"
    DUMP = "dump"
