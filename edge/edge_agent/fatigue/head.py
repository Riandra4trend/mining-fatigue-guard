"""Head pose rules relative to the operator's calibrated forward pose: eyes off the road and nodding off.

* Eyes off road: the head turned past ``eyes_off_road_yaw_deg`` or lowered past ``eyes_off_road_pitch_deg`` for
  ``eyes_off_road_s`` while the truck moves. A mirror check is a glance of about a second, so it stays below the
  limit; the way back needs a few degrees more, so jitter at the boundary does not restart the clock
* Nod: the head drops ``nod_pitch_deg`` within ``nod_drop_s`` while the eyes are closing or cannot be seen. A quick
  drop with open eyes is a deliberate look down, which the eyes-off-road rule already covers
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass

from guard_contracts.config import FatigueThresholds

from .tunable import Tunable

RETURN_MARGIN_DEG = 5.0
NOD_HOLD_S = 1.0
NEAR_FORWARD_SHARE = 1.0 / 3.0


@dataclass(frozen=True, slots=True)
class HeadState:
    eyes_off_road: bool
    off_road_for: float
    nod: bool


class HeadPoseMonitor(Tunable):
    def __init__(self, thresholds: FatigueThresholds) -> None:
        super().__init__(thresholds)
        self._off_since: float | None = None
        self._history: deque[tuple[float, float]] = deque()
        self._nod_until = float("-inf")

    def _looking_away(self, pitch_rel: float, yaw_rel: float) -> bool:
        if self._off_since is None:
            return abs(yaw_rel) >= self._t.eyes_off_road_yaw_deg or pitch_rel <= -self._t.eyes_off_road_pitch_deg
        back_yaw = abs(yaw_rel) < self._t.eyes_off_road_yaw_deg - RETURN_MARGIN_DEG
        back_pitch = pitch_rel > -(self._t.eyes_off_road_pitch_deg - RETURN_MARGIN_DEG)
        return not (back_yaw and back_pitch)

    def _nod(self, t: float, pitch_rel: float, eyes_closing: bool) -> bool:
        self._history.append((t, pitch_rel))
        while self._history and self._history[0][0] < t - self._t.nod_drop_s:
            self._history.popleft()
        dropped = pitch_rel <= -self._t.nod_pitch_deg
        was_forward = any(p >= -self._t.nod_pitch_deg * NEAR_FORWARD_SHARE for _, p in self._history)
        if dropped and was_forward and eyes_closing:
            self._nod_until = t + NOD_HOLD_S
        return t <= self._nod_until

    def update(
        self, t: float, pitch_rel: float | None, yaw_rel: float | None, eyes_closing: bool, moving: bool
    ) -> HeadState:
        if pitch_rel is None or yaw_rel is None:
            self._history.clear()
            return HeadState(eyes_off_road=False, off_road_for=0.0, nod=t <= self._nod_until)
        nod = self._nod(t, pitch_rel, eyes_closing)
        if not self._looking_away(pitch_rel, yaw_rel):
            self._off_since = None
            return HeadState(eyes_off_road=False, off_road_for=0.0, nod=nod)
        if self._off_since is None:
            self._off_since = t
        off_for = t - self._off_since
        return HeadState(eyes_off_road=moving and off_for >= self._t.eyes_off_road_s, off_road_for=off_for, nod=nod)
