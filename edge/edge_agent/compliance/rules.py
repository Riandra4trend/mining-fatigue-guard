"""Driving rules on telemetry: zone speed limits, harsh braking and acceleration, stops in no-stop zones."""

from __future__ import annotations

import math
from dataclasses import dataclass

from guard_contracts.config import ComplianceThresholds
from guard_contracts.enums import EventKind
from guard_contracts.events import Position
from guard_contracts.geometry import Point

from .zones import ZoneState

GRAVITY_G = 1.0


@dataclass(frozen=True, slots=True)
class TelemetrySample:
    """One sample from the cab: GNSS fix (lat, lon, accuracy, speed, heading) and the IMU's forward axis in g."""

    t: float
    lat: float
    lon: float
    accuracy_m: float
    speed_kmh: float
    heading_deg: float
    accel_long_g: float

    def position(self, point: Point) -> Position:
        """The fix as it travels with events and heartbeats, with the site coordinates computed from it."""
        return Position(
            lat=self.lat,
            lon=self.lon,
            x=round(point[0], 1),
            y=round(point[1], 1),
            accuracy_m=self.accuracy_m,
            speed_kmh=round(self.speed_kmh, 1),
            heading_deg=self.heading_deg % 360.0,
        )


@dataclass(frozen=True, slots=True)
class RuleChange:
    kind: EventKind
    active: bool
    metrics: dict[str, float]


@dataclass(frozen=True, slots=True)
class MotionRecord:
    kind: EventKind
    t: float
    metrics: dict[str, float]


class OverspeedRule:
    """Over ``limit + tolerance`` for ``overspeed_min_s`` raises; back at or under the limit for ``clear_s`` clears."""

    def __init__(self, thresholds: ComplianceThresholds) -> None:
        self.t = thresholds
        self.active = False
        self._since: float | None = None
        self._peak = 0.0
        self._limit = 0.0

    def update(self, sample: TelemetrySample, zones: ZoneState) -> RuleChange | None:
        over = sample.speed_kmh > zones.limit_kmh + self.t.overspeed_tolerance_kmh
        under = sample.speed_kmh <= zones.limit_kmh
        if self.active:
            self._peak = max(self._peak, sample.speed_kmh)
            self._since = (self._since if self._since is not None else sample.t) if under else None
            if self._since is not None and sample.t - self._since >= self.t.overspeed_clear_s:
                self.active, self._since = False, None
                return RuleChange(
                    EventKind.OVERSPEED, False, {"peak_kmh": round(self._peak, 1), "limit_kmh": self._limit}
                )
            return None
        self._since = (self._since if self._since is not None else sample.t) if over else None
        if self._since is not None and sample.t - self._since >= self.t.overspeed_min_s:
            self.active, self._since = True, None
            self._peak, self._limit = sample.speed_kmh, zones.limit_kmh
            metrics = {"speed_kmh": round(sample.speed_kmh, 1), "limit_kmh": zones.limit_kmh}
            return RuleChange(EventKind.OVERSPEED, True, metrics)
        return None


class NoStopRule:
    """Stopped (under ``stop_speed_kmh``) inside a no-stop zone such as a ramp for ``no_stop_min_s``."""

    def __init__(self, thresholds: ComplianceThresholds) -> None:
        self.t = thresholds
        self.active = False
        self._since: float | None = None

    def update(self, sample: TelemetrySample, zones: ZoneState) -> RuleChange | None:
        in_zone = zones.no_stop_zone is not None
        if self.active:
            if not in_zone or sample.speed_kmh >= self.t.moving_speed_kmh:
                self.active = False
                return RuleChange(EventKind.NO_STOP_ZONE_STOP, False, {"speed_kmh": round(sample.speed_kmh, 1)})
            return None
        stopped = in_zone and sample.speed_kmh < self.t.stop_speed_kmh
        self._since = (self._since if self._since is not None else sample.t) if stopped else None
        if self._since is not None and sample.t - self._since >= self.t.no_stop_min_s:
            self.active = True
            return RuleChange(EventKind.NO_STOP_ZONE_STOP, True, {"stopped_s": round(sample.t - self._since, 1)})
        return None


class HarshMotionRule:
    """Harsh braking or acceleration from the IMU, corrected for road grade and confirmed by GNSS speed.

    On a ramp, gravity puts a steady component on the forward axis: about 0.1 g on a 10 percent descent, which reads
    like braking. The grade comes from the surveyed ramp in the site layout, because GNSS altitude is too noisy over
    a few metres to derive it. The corrected signal is low-pass filtered, must stay past the threshold for
    ``harsh_min_s`` and the GNSS speed must change by ``harsh_confirm_speed_change_kmh`` before it counts.
    """

    def __init__(self, thresholds: ComplianceThresholds) -> None:
        self.t = thresholds
        self._filtered: float | None = None
        self._last_t: float | None = None
        self._excursion: tuple[EventKind, float, float] | None = None
        self._peak = 0.0
        self._cooldown_until = float("-inf")

    def corrected(self, sample: TelemetrySample, grade: float) -> float:
        return sample.accel_long_g - GRAVITY_G * math.sin(math.atan(grade))

    def _filter(self, t: float, value: float) -> float:
        if self._filtered is None or self._last_t is None:
            self._filtered = value
        else:
            alpha = 1.0 - math.exp(-max(0.0, t - self._last_t) / self.t.accel_filter_tau_s)
            self._filtered += alpha * (value - self._filtered)
        self._last_t = t
        return self._filtered

    def update(self, sample: TelemetrySample, zones: ZoneState) -> MotionRecord | None:
        value = self._filter(sample.t, self.corrected(sample, zones.grade))
        kind = (
            EventKind.HARSH_BRAKING
            if value <= -self.t.harsh_brake_g
            else EventKind.HARSH_ACCELERATION
            if value >= self.t.harsh_accel_g
            else None
        )
        if self._excursion is not None and kind == self._excursion[0]:
            self._peak = max(self._peak, abs(value))
            return None
        record = self._close(sample)
        if kind is not None and sample.t >= self._cooldown_until:
            self._excursion, self._peak = (kind, sample.t, sample.speed_kmh), abs(value)
        return record

    def _close(self, sample: TelemetrySample) -> MotionRecord | None:
        if self._excursion is None:
            return None
        kind, start_t, start_speed = self._excursion
        self._excursion = None
        change = sample.speed_kmh - start_speed
        confirmed = -change if kind == EventKind.HARSH_BRAKING else change
        if sample.t - start_t < self.t.harsh_min_s or confirmed < self.t.harsh_confirm_speed_change_kmh:
            return None
        self._cooldown_until = sample.t + self.t.harsh_cooldown_s
        metrics = {
            "peak_g": round(self._peak, 3),
            "speed_change_kmh": round(change, 1),
            "duration_s": round(sample.t - start_t, 2),
        }
        return MotionRecord(kind, start_t, metrics)
