"""Turns per-frame face signals into the fatigue and distraction conditions active on each frame.

Eye closure is only judged while the operator looks at the road: a glance down at the dashboard lowers the eyelids
much as drowsiness does, and a turned head foreshortens the eyes, so outside that cone the eyes count as "not
assessable" rather than open or closed. The head rules cover that cone instead, using the last closure seen inside
it: a fast head drop that follows closed eyes is nodding off, one that follows open eyes is a look at the dashboard.
"""

from __future__ import annotations

from dataclasses import dataclass

from guard_contracts.config import FatigueThresholds
from guard_contracts.enums import EventKind

from ..signals.extractor import FaceSignals
from .calibration import OperatorBaseline
from .closure import BlinkStats, EyeClosureTracker
from .head import HeadPoseMonitor
from .perclos import PerclosWindow
from .yawn import YawnDetector


@dataclass(frozen=True, slots=True)
class FatigueTick:
    t: float
    face: bool
    conditions: list[EventKind]
    ear: float | None
    closure: float | None
    pitch_rel: float | None
    yaw_rel: float | None
    perclos: float | None
    closed_for: float
    off_road_for: float
    missing_for: float
    slow_blinks: int
    yawns: int
    blinks_per_min: float
    open_ear: float

    def metrics(self) -> dict[str, float]:
        """The numbers an event carries; built only when an event is emitted, not on every frame."""
        values: dict[str, float] = {
            "closed_s": round(self.closed_for, 3),
            "off_road_s": round(self.off_road_for, 2),
            "face_missing_s": round(self.missing_for, 2),
            "slow_blinks": float(self.slow_blinks),
            "yawns": float(self.yawns),
            "blinks_per_min": round(self.blinks_per_min, 1),
            "baseline_open_ear": round(self.open_ear, 4),
        }
        optional = (("closure", self.closure), ("perclos", self.perclos), ("pitch_rel", self.pitch_rel))
        for key, value in (*optional, ("yaw_rel", self.yaw_rel)):
            if value is not None:
                values[key] = round(value, 3)
        return values


class FatigueMonitor:
    def __init__(self, thresholds: FatigueThresholds, baseline: OperatorBaseline) -> None:
        self._t = thresholds
        self.baseline = baseline
        self._closure = EyeClosureTracker(thresholds)
        self._blinks = BlinkStats(thresholds)
        self._perclos = PerclosWindow(thresholds.perclos_window_s, thresholds.perclos_min_coverage)
        self._perclos_high = False
        self._yawn = YawnDetector(thresholds)
        self._head = HeadPoseMonitor(thresholds)
        self._missing_since: float | None = None
        self._last_closure: float | None = None

    def set_baseline(self, baseline: OperatorBaseline) -> None:
        self.baseline = baseline

    def set_thresholds(self, thresholds: FatigueThresholds) -> None:
        """New thresholds apply from the next frame; a closure, a yawn or a PERCLOS window in progress is kept."""
        self._t = thresholds
        for detector in (self._closure, self._blinks, self._yawn, self._head):
            detector.set_thresholds(thresholds)
        self._perclos.reconfigure(thresholds.perclos_window_s, thresholds.perclos_min_coverage)

    def _relative_pose(self, signals: FaceSignals) -> tuple[float | None, float | None]:
        if signals.pitch is None or signals.yaw is None:
            return None, None
        return signals.pitch - self.baseline.pitch0, signals.yaw - self.baseline.yaw0

    def _assessable(self, pitch_rel: float | None, yaw_rel: float | None) -> bool:
        if pitch_rel is None or yaw_rel is None:
            return False
        return abs(yaw_rel) < self._t.eyes_off_road_yaw_deg and pitch_rel > -self._t.eyes_off_road_pitch_deg

    def _update_perclos(self, t: float, closure: float | None) -> float | None:
        self._perclos.add(t, None if closure is None else closure >= self._t.closed_fraction)
        value = self._perclos.value()
        if value is None:
            self._perclos_high = False
        elif value >= self._t.perclos_caution:
            self._perclos_high = True
        elif value < self._t.perclos_clear:
            self._perclos_high = False
        return value

    def update(self, signals: FaceSignals, speed_kmh: float | None) -> FatigueTick:
        t = signals.t
        moving = speed_kmh is None or speed_kmh >= self._t.min_speed_kmh_for_distraction
        self._missing_since = None if signals.face else (t if self._missing_since is None else self._missing_since)
        pitch_rel, yaw_rel = self._relative_pose(signals)
        closure = None
        if signals.face and signals.ear is not None and self._assessable(pitch_rel, yaw_rel):
            closure = self.baseline.closure(signals.ear)
        if closure is not None:
            self._last_closure = closure
        elif not signals.face:
            self._last_closure = None
        closure_state = self._closure.update(t, closure)
        if closure_state.finished is not None:
            self._blinks.add(closure_state.finished)
        perclos = self._update_perclos(t, closure)
        self._yawn.update(t, signals.mar if signals.face else None, self.baseline.mar_closed)
        head_ready = not self.baseline.population_default
        last_seen = closure if closure is not None else self._last_closure
        eyes_closing = last_seen is None or last_seen >= self._t.reopen_fraction
        head = self._head.update(
            t, pitch_rel if head_ready else None, yaw_rel if head_ready else None, eyes_closing, moving
        )
        missing_for = 0.0 if self._missing_since is None else t - self._missing_since
        slow_blinks = self._blinks.slow_blinks(t)
        conditions = [
            kind
            for kind, active in (
                (EventKind.MICROSLEEP, closure_state.microsleep),
                (EventKind.HEAD_NOD, head.nod),
                (EventKind.EYES_OFF_ROAD, head.eyes_off_road),
                (EventKind.PERCLOS_HIGH, self._perclos_high),
                (EventKind.FACE_NOT_VISIBLE, moving and missing_for >= self._t.face_missing_s),
                (EventKind.SLOW_BLINKS, slow_blinks >= self._t.slow_blink_caution_count),
                (EventKind.FREQUENT_YAWNING, self._yawn.frequent(t)),
            )
            if active
        ]
        return FatigueTick(
            t=t,
            face=signals.face,
            conditions=conditions,
            ear=signals.ear,
            closure=closure,
            pitch_rel=pitch_rel,
            yaw_rel=yaw_rel,
            perclos=perclos,
            closed_for=closure_state.closed_for,
            off_road_for=head.off_road_for,
            missing_for=missing_for,
            slow_blinks=slow_blinks,
            yawns=self._yawn.recent(t),
            blinks_per_min=self._blinks.blinks_per_minute(t),
            open_ear=self.baseline.open_ear,
        )
