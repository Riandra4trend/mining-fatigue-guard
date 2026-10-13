"""The alarm catalogue: every event kind has one priority, one in-cab level and one rule for acknowledgement.

Following ANSI/ISA-18.2 practice, only kinds that need a timely supervisor response are alarms (``requires_ack``).
A harsh brake that is already over, or a cluster of slow blinks, is recorded for review and coaching instead of
adding to the queue a supervisor must clear.

``shelvable`` marks the alarms a supervisor may shelve for a limited time when a known equipment or site problem keeps
raising them (a misaligned camera, a blocked lens, a speed zone drawn too tight). Microsleeps, head nods, rising eye
closure and stops in a no-stop zone can never be shelved: they mean a person may be asleep at the wheel or a truck is
stopped where it can be hit. Shelving only changes the control-room queue; the cab alarm always sounds.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum

from .enums import SEVERITY_RANK, AlarmLevel, EventKind, Severity


class Channel(StrEnum):
    DRIVER = "driver"
    COMPLIANCE = "compliance"
    SYSTEM = "system"


@dataclass(frozen=True, slots=True)
class KindSpec:
    severity: Severity
    cab_level: AlarmLevel
    requires_ack: bool
    channel: Channel
    shelvable: bool = False


CATALOG: dict[EventKind, KindSpec] = {
    EventKind.MICROSLEEP: KindSpec(Severity.CRITICAL, AlarmLevel.ALARM, True, Channel.DRIVER),
    EventKind.HEAD_NOD: KindSpec(Severity.CRITICAL, AlarmLevel.ALARM, True, Channel.DRIVER),
    EventKind.EYES_OFF_ROAD: KindSpec(Severity.WARNING, AlarmLevel.ALARM, True, Channel.DRIVER, shelvable=True),
    EventKind.PHONE_USE: KindSpec(Severity.WARNING, AlarmLevel.ALARM, True, Channel.DRIVER, shelvable=True),
    EventKind.PERCLOS_HIGH: KindSpec(Severity.WARNING, AlarmLevel.CAUTION, True, Channel.DRIVER),
    EventKind.FACE_NOT_VISIBLE: KindSpec(Severity.WARNING, AlarmLevel.CAUTION, True, Channel.DRIVER, shelvable=True),
    EventKind.SLOW_BLINKS: KindSpec(Severity.INFO, AlarmLevel.CAUTION, False, Channel.DRIVER),
    EventKind.FREQUENT_YAWNING: KindSpec(Severity.INFO, AlarmLevel.CAUTION, False, Channel.DRIVER),
    EventKind.OVERSPEED: KindSpec(Severity.WARNING, AlarmLevel.CAUTION, True, Channel.COMPLIANCE, shelvable=True),
    EventKind.NO_STOP_ZONE_STOP: KindSpec(Severity.CRITICAL, AlarmLevel.CAUTION, True, Channel.COMPLIANCE),
    EventKind.HARSH_BRAKING: KindSpec(Severity.INFO, AlarmLevel.NORMAL, False, Channel.COMPLIANCE),
    EventKind.HARSH_ACCELERATION: KindSpec(Severity.INFO, AlarmLevel.NORMAL, False, Channel.COMPLIANCE),
    EventKind.CALIBRATION_SUSPECT: KindSpec(Severity.INFO, AlarmLevel.NORMAL, False, Channel.SYSTEM),
}


def spec(kind: EventKind) -> KindSpec:
    return CATALOG[kind]


def most_severe(kinds: list[EventKind]) -> EventKind:
    """The kind with the highest priority; the first one wins a tie, so an episode keeps the cause that opened it."""
    return max(kinds, key=lambda kind: SEVERITY_RANK[CATALOG[kind].severity])
