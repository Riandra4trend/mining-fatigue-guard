"""Shift-start calibration inside the pipeline: retries on failure and checks the result against the stored one."""

from __future__ import annotations

import logging

from guard_contracts.config import FatigueThresholds
from guard_contracts.enums import CalibrationStatus, EventKind

from ..fatigue.calibration import (
    CalibrationError,
    Calibrator,
    OperatorBaseline,
    eye_drop,
    population_baseline,
    with_pose,
)
from ..signals.extractor import FaceSignals
from ..storage.baselines import BaselineStore
from .events import EventContext, EventFactory, Identity

log = logging.getLogger(__name__)

UNASSIGNED_OPERATOR = "unassigned"


class CalibrationStep:
    def __init__(
        self, identity: Identity, thresholds: FatigueThresholds, baselines: BaselineStore, events: EventFactory
    ) -> None:
        self._operator = identity.operator_id or UNASSIGNED_OPERATOR
        self._has_operator = identity.operator_id is not None
        self._thresholds = thresholds
        self._baselines = baselines
        self._events = events
        self._calibrator: Calibrator | None = None
        self.baseline = population_baseline(self._operator)
        self.status = CalibrationStatus.PENDING
        self.failures = 0

    @property
    def running(self) -> bool:
        return self.status == CalibrationStatus.PENDING

    def set_thresholds(self, thresholds: FatigueThresholds) -> None:
        self._thresholds = thresholds

    def step(self, signals: FaceSignals, context: EventContext) -> OperatorBaseline | None:
        """Feeds one frame; returns the baseline on the frame calibration completes."""
        if not self.running:
            return None
        if self._calibrator is None:
            self._calibrator = Calibrator(self._operator, self._thresholds, signals.t)
        self._calibrator.add(signals)
        if not self._calibrator.due(signals.t):
            return None
        try:
            measured = self._calibrator.result()
        except CalibrationError as error:
            self.failures += 1
            log.warning("calibration failed, starting again", extra={"reason": error.reason, "attempt": self.failures})
            self._calibrator = Calibrator(self._operator, self._thresholds, signals.t)
            return None
        stored = self._baselines.get(self._operator) if self._has_operator else None
        if stored is not None and eye_drop(measured, stored) > self._thresholds.baseline_drift_ratio:
            self.baseline = with_pose(stored, measured.pitch0, measured.yaw0)
            self.status = CalibrationStatus.SUSPECT
            metrics = {
                "measured_open_ear": round(measured.open_ear, 4),
                "stored_open_ear": round(stored.open_ear, 4),
                "eye_drop": round(eye_drop(measured, stored), 3),
            }
            self._events.record(
                signals.t, EventKind.CALIBRATION_SUSPECT, EventContext(context.position, context.zone_id, metrics)
            )
        else:
            if self._has_operator:
                self._baselines.put(measured)
            self.baseline = measured
            self.status = CalibrationStatus.CALIBRATED
        self._calibrator = None
        log.info(
            "operator calibrated",
            extra={
                "status": self.status.value,
                "open_ear": round(self.baseline.open_ear, 4),
                "closed_ear": round(self.baseline.closed_ear, 4),
                "samples": measured.samples,
            },
        )
        return self.baseline
