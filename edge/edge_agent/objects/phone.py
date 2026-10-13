"""Phone use while driving, from object detections near the operator.

A single detection proves little: detectors flicker, and a radio handset or a dark glove can look like a phone for a
frame. So the rule needs a phone in at least ``phone_min_share`` of the detector runs over ``phone_window_s``, close to
the operator (the face box widened to where hands hold a phone), while the truck moves. Once raised it holds until
``CLEAR_RUNS`` detector runs in a row (about 1.3 s at 3 Hz) see no phone, so a hand briefly covering the phone, or a
detector that misses it now and then, does not end and restart the episode. A phone used while parked is allowed and
raises nothing.
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass

from guard_contracts.config import FatigueThresholds

from ..landmarks.types import Box, Detection
from .coco import PHONE_LABEL

REGION_SIDE_WIDTHS = 1.5
REGION_UP_HEIGHTS = 0.5
REGION_DOWN_HEIGHTS = 3.0
MIN_RUNS = 3
CLEAR_RUNS = 4


@dataclass(frozen=True, slots=True)
class PhoneState:
    active: bool
    share: float | None
    score: float
    active_for: float

    def metrics(self) -> dict[str, float]:
        values = {"phone_score": round(self.score, 3), "phone_s": round(self.active_for, 2)}
        return values if self.share is None else {**values, "phone_share": round(self.share, 3)}


def operator_region(face: Box) -> Box:
    """Where a phone in the operator's hands can appear: beside the face and down to chest height."""
    x0, y0, x1, y1 = face
    width, height = x1 - x0, y1 - y0
    return (
        x0 - REGION_SIDE_WIDTHS * width,
        y0 - REGION_UP_HEIGHTS * height,
        x1 + REGION_SIDE_WIDTHS * width,
        y1 + REGION_DOWN_HEIGHTS * height,
    )


def overlaps(first: Box, second: Box) -> bool:
    return first[0] < second[2] and second[0] < first[2] and first[1] < second[3] and second[1] < first[3]


def phone_score(detections: list[Detection], face: Box | None, min_score: float) -> float:
    """The best phone confidence near the operator; anywhere in view when the face is not located."""
    region = None if face is None else operator_region(face)
    scores = [
        detection.score
        for detection in detections
        if detection.label == PHONE_LABEL
        and detection.score >= min_score
        and (region is None or overlaps(detection.box, region))
    ]
    return max(scores, default=0.0)


class PhoneUseMonitor:
    def __init__(self, thresholds: FatigueThresholds) -> None:
        self._t = thresholds
        self._runs: deque[tuple[float, float]] = deque()
        self._since: float | None = None

    @property
    def active(self) -> bool:
        return self._since is not None

    def set_thresholds(self, thresholds: FatigueThresholds) -> None:
        self._t = thresholds

    def _share(self) -> float | None:
        if len(self._runs) < MIN_RUNS:
            return None
        return sum(1 for _, score in self._runs if score > 0.0) / len(self._runs)

    def _put_away(self) -> bool:
        recent = list(self._runs)[-CLEAR_RUNS:]
        return len(recent) == CLEAR_RUNS and all(score == 0.0 for _, score in recent)

    def update(self, t: float, detections: list[Detection] | None, face: Box | None, moving: bool) -> PhoneState:
        """Feeds one frame; ``detections`` is ``None`` on frames the detector did not run on."""
        if detections is not None:
            self._runs.append((t, phone_score(detections, face, self._t.phone_min_score)))
        while self._runs and self._runs[0][0] < t - self._t.phone_window_s:
            self._runs.popleft()
        share = self._share()
        if share is None or not moving or (self.active and self._put_away()):
            self._since = None
        elif not self.active and share >= self._t.phone_min_share:
            self._since = t
        score = max((value for _, value in self._runs), default=0.0)
        active_for = 0.0 if self._since is None else t - self._since
        return PhoneState(self.active, share, score, active_for)
