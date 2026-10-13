"""Per-operator baseline, measured at the start of a shift and then frozen for the shift.

Fixed EAR thresholds fail across faces, safety glasses and camera angles: an operator with narrow eyes looks
"closed" to a threshold set for wide eyes. Calibration measures the operator's own open-eye EAR, the depth of their
blinks, their resting mouth and their forward head pose. The baseline is not adapted afterwards, because a baseline
that kept learning would slowly accept drowsy eyes as normal.
"""

from __future__ import annotations

import statistics
from dataclasses import dataclass, replace

from guard_contracts.config import FatigueThresholds

from ..signals.extractor import FaceSignals

POPULATION_OPEN_EAR = 0.28
POPULATION_CLOSED_EAR = 0.08
POPULATION_MAR = 0.05
FORWARD_WINDOW_DEG = 15.0
BLINK_TROUGH_RATIO = 0.6
MIN_TROUGHS = 2
CLOSED_FALLBACK_RATIO = 0.3
CLOSED_MIN_RATIO = 0.1
CLOSED_MAX_RATIO = 0.6
OPEN_EAR_MIN = 0.12
OPEN_EAR_MAX = 0.5
MIN_FORWARD_SAMPLES = 30


@dataclass(frozen=True, slots=True)
class OperatorBaseline:
    operator_id: str
    open_ear: float
    closed_ear: float
    mar_closed: float
    pitch0: float
    yaw0: float
    samples: int
    population_default: bool = False

    def closure(self, ear: float) -> float:
        """0 for the operator's open eyes, 1 for their closed eyes."""
        span = self.open_ear - self.closed_ear
        return min(1.0, max(0.0, (self.open_ear - ear) / span))


def population_baseline(operator_id: str) -> OperatorBaseline:
    """Used only until calibration finishes, and only for eye closure; head rules wait for a real baseline."""
    return OperatorBaseline(
        operator_id=operator_id,
        open_ear=POPULATION_OPEN_EAR,
        closed_ear=POPULATION_CLOSED_EAR,
        mar_closed=POPULATION_MAR,
        pitch0=0.0,
        yaw0=0.0,
        samples=0,
        population_default=True,
    )


class CalibrationError(Exception):
    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason


def _blink_depth(ears: list[float], open_ear: float) -> float:
    """The closed-eye EAR from the deepest frame of each blink seen during calibration."""
    troughs: list[float] = []
    current: float | None = None
    for ear in ears:
        if ear < BLINK_TROUGH_RATIO * open_ear:
            current = ear if current is None else min(current, ear)
        elif current is not None:
            troughs.append(current)
            current = None
    if len(troughs) < MIN_TROUGHS:
        closed = CLOSED_FALLBACK_RATIO * open_ear
    else:
        closed = statistics.quantiles(troughs, n=4)[0] if len(troughs) >= 4 else min(troughs)
    return min(CLOSED_MAX_RATIO * open_ear, max(CLOSED_MIN_RATIO * open_ear, closed))


class Calibrator:
    def __init__(self, operator_id: str, thresholds: FatigueThresholds, start_t: float) -> None:
        self.operator_id = operator_id
        self._thresholds = thresholds
        self.start_t = start_t
        self._frames = 0
        self._faces: list[FaceSignals] = []

    def add(self, signals: FaceSignals) -> None:
        self._frames += 1
        if signals.face and signals.ear is not None and signals.pitch is not None and signals.yaw is not None:
            self._faces.append(signals)

    def due(self, t: float) -> bool:
        return t - self.start_t >= self._thresholds.calibration_s

    def result(self) -> OperatorBaseline:
        if self._frames == 0 or len(self._faces) / self._frames < self._thresholds.calibration_min_face_ratio:
            raise CalibrationError("face_not_visible")
        pitch0 = statistics.median(s.pitch for s in self._faces if s.pitch is not None)
        yaw0 = statistics.median(s.yaw for s in self._faces if s.yaw is not None)
        forward = [
            s
            for s in self._faces
            if s.pitch is not None
            and s.yaw is not None
            and abs(s.pitch - pitch0) <= FORWARD_WINDOW_DEG
            and abs(s.yaw - yaw0) <= FORWARD_WINDOW_DEG
        ]
        if len(forward) < MIN_FORWARD_SAMPLES:
            raise CalibrationError("head_not_forward")
        ears = [s.ear for s in forward if s.ear is not None]
        open_ear = statistics.median(ears)
        if not OPEN_EAR_MIN <= open_ear <= OPEN_EAR_MAX:
            raise CalibrationError("implausible_eye_ratio")
        mars = [s.mar for s in forward if s.mar is not None]
        mar_closed = statistics.quantiles(mars, n=4)[0] if len(mars) >= 4 else POPULATION_MAR
        return OperatorBaseline(
            operator_id=self.operator_id,
            open_ear=open_ear,
            closed_ear=_blink_depth(ears, open_ear),
            mar_closed=mar_closed,
            pitch0=pitch0,
            yaw0=yaw0,
            samples=len(forward),
        )


def eye_drop(new: OperatorBaseline, stored: OperatorBaseline) -> float:
    """How much less open the eyes are than in the operator's stored baseline (0.3 means 30 percent less).

    Only this direction is suspicious: an operator who is already drowsy at login calibrates half-closed eyes as
    "open", and every later closure would then look smaller than it is. Wider eyes than usual only make the
    detectors more sensitive.
    """
    return (stored.open_ear - new.open_ear) / stored.open_ear


def with_pose(baseline: OperatorBaseline, pitch0: float, yaw0: float) -> OperatorBaseline:
    return replace(baseline, pitch0=pitch0, yaw0=yaw0)
