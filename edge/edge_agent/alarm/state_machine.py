"""The in-cab operator state: NORMAL, CAUTION and ALARM, with hysteresis and minimum durations.

* Up: ALARM is entered on the frame an alarm-level condition appears, because those conditions are already time
  qualified (a microsleep is 0.5 s of closed eyes); CAUTION needs its conditions for ``caution_enter_s``
* Down: ALARM holds for at least ``alarm_min_s`` so the cab alarm is long enough to wake someone, then needs
  ``alarm_clear_s`` without alarm conditions, and steps down to CAUTION rather than straight to NORMAL. CAUTION
  needs ``caution_clear_s`` of quiet before NORMAL

So a condition that flickers on and off produces one state change, not one per flicker.
"""

from __future__ import annotations

from dataclasses import dataclass

from guard_contracts.catalog import spec
from guard_contracts.config import AlarmTiming
from guard_contracts.enums import AlarmLevel, EventKind


@dataclass(frozen=True, slots=True)
class Transition:
    t: float
    previous: AlarmLevel
    current: AlarmLevel
    causes: tuple[EventKind, ...]

    def log_fields(self) -> dict[str, object]:
        return {"from": self.previous.name, "to": self.current.name, "causes": [kind.value for kind in self.causes]}


def requested_level(active: list[EventKind]) -> AlarmLevel:
    return max((spec(kind).cab_level for kind in active), default=AlarmLevel.NORMAL)


class AlarmStateMachine:
    def __init__(self, timing: AlarmTiming) -> None:
        self._timing = timing
        self.level = AlarmLevel.NORMAL
        self._entered_at = 0.0
        self._caution_wanted_since: float | None = None
        self._below_alarm_since: float | None = None
        self._quiet_since: float | None = None

    def set_timing(self, timing: AlarmTiming) -> None:
        self._timing = timing

    def _track(self, t: float, wanted: AlarmLevel) -> None:
        if wanted >= AlarmLevel.CAUTION:
            self._caution_wanted_since = t if self._caution_wanted_since is None else self._caution_wanted_since
        else:
            self._caution_wanted_since = None
        if wanted < AlarmLevel.ALARM:
            self._below_alarm_since = t if self._below_alarm_since is None else self._below_alarm_since
        else:
            self._below_alarm_since = None
        if wanted == AlarmLevel.NORMAL:
            self._quiet_since = t if self._quiet_since is None else self._quiet_since
        else:
            self._quiet_since = None

    def _next(self, t: float, wanted: AlarmLevel) -> AlarmLevel:
        timing = self._timing
        if wanted == AlarmLevel.ALARM:
            return AlarmLevel.ALARM
        if self.level == AlarmLevel.ALARM:
            held = t - self._entered_at >= timing.alarm_min_s
            cleared = self._below_alarm_since is not None and t - self._below_alarm_since >= timing.alarm_clear_s
            return AlarmLevel.CAUTION if held and cleared else AlarmLevel.ALARM
        if self.level == AlarmLevel.NORMAL:
            since = self._caution_wanted_since
            return AlarmLevel.CAUTION if since is not None and t - since >= timing.caution_enter_s else self.level
        quiet = self._quiet_since is not None and t - self._quiet_since >= timing.caution_clear_s
        return AlarmLevel.NORMAL if quiet else AlarmLevel.CAUTION

    def update(self, t: float, active: list[EventKind]) -> Transition | None:
        wanted = requested_level(active)
        self._track(t, wanted)
        level = self._next(t, wanted)
        if level == self.level:
            return None
        transition = Transition(t=t, previous=self.level, current=level, causes=tuple(active))
        self.level = level
        self._entered_at = t
        return transition
