"""Base for the fatigue detectors: thresholds can change live while a detector keeps its state."""

from __future__ import annotations

from guard_contracts.config import FatigueThresholds


class Tunable:
    def __init__(self, thresholds: FatigueThresholds) -> None:
        self._t = thresholds

    def set_thresholds(self, thresholds: FatigueThresholds) -> None:
        self._t = thresholds
