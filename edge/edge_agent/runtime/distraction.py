"""Phone-use detection inside the pipeline: the object detector runs at its own, lower rate and feeds the rule.

The detector costs far more per frame than the landmark math, so it runs ``phone_detect_hz`` times a second (3 by
default) rather than on every frame. A detector failure is logged once a minute and treated as a skipped run, never
as "no phone": the rule then simply has fewer runs to judge from.
"""

from __future__ import annotations

import logging

from guard_contracts.config import FatigueThresholds
from guard_contracts.enums import EventKind
from guard_contracts.log_throttle import ThrottledLogger

from ..landmarks.types import Detection, FaceKeypoints, Frame, ObjectDetector
from ..objects.phone import PhoneState, PhoneUseMonitor

log = logging.getLogger(__name__)
throttled = ThrottledLogger(log)

IDLE = PhoneState(active=False, share=None, score=0.0, active_for=0.0)


class PhoneStep:
    def __init__(self, detector: ObjectDetector | None, thresholds: FatigueThresholds) -> None:
        self._detector = detector
        self._t = thresholds
        self._monitor = PhoneUseMonitor(thresholds)
        self._next_t: float | None = None
        self.last = IDLE

    @property
    def enabled(self) -> bool:
        return self._detector is not None

    def set_thresholds(self, thresholds: FatigueThresholds) -> None:
        self._t = thresholds
        self._monitor.set_thresholds(thresholds)

    def _run(self, frame: Frame) -> list[Detection] | None:
        if self._detector is None:
            return None
        period = 1.0 / self._t.phone_detect_hz
        if self._next_t is not None and frame.t < self._next_t:
            return None
        self._next_t = frame.t + period
        try:
            return self._detector.detect(frame)
        except (RuntimeError, ValueError, OSError):
            throttled.log(logging.WARNING, "detector", "object detector failed on a frame", exc_info=True)
            return None

    def step(self, frame: Frame, keypoints: FaceKeypoints | None, speed_kmh: float | None) -> PhoneState:
        if self._detector is None:
            return IDLE
        detections = self._run(frame)
        face = None if keypoints is None or detections is None else keypoints.bounding_box()
        moving = speed_kmh is None or speed_kmh >= self._t.min_speed_kmh_for_distraction
        self.last = self._monitor.update(frame.t, detections, face, moving)
        return self.last

    @property
    def conditions(self) -> list[EventKind]:
        return [EventKind.PHONE_USE] if self.last.active else []
