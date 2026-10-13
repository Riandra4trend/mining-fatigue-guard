"""Yawns from the mouth aspect ratio, judged against the operator's own closed-mouth baseline.

Talking opens the mouth briefly and often; a yawn holds it wide open. So a yawn needs the MAR above the baseline by
``yawn_mar_delta`` for ``yawn_min_s``, and it is counted once, however long it lasts. One yawn says little; several
within ``yawn_window_s`` are a caution sign.
"""

from __future__ import annotations

from collections import deque

from guard_contracts.config import FatigueThresholds

from .tunable import Tunable

CLOSE_MARGIN = 0.1


class YawnDetector(Tunable):
    def __init__(self, thresholds: FatigueThresholds) -> None:
        super().__init__(thresholds)
        self._open_since: float | None = None
        self._counted = False
        self._yawns: deque[float] = deque()

    def update(self, t: float, mar: float | None, mar_closed: float) -> bool:
        """Feed one frame; returns ``True`` on the frame a new yawn is confirmed."""
        threshold = mar_closed + self._t.yawn_mar_delta
        if mar is None or mar < threshold - CLOSE_MARGIN:
            self._open_since = None
            self._counted = False
            return False
        if mar < threshold:
            return False
        if self._open_since is None:
            self._open_since = t
        if not self._counted and t - self._open_since >= self._t.yawn_min_s:
            self._counted = True
            self._yawns.append(t)
            return True
        return False

    def recent(self, t: float) -> int:
        horizon = t - self._t.yawn_window_s
        while self._yawns and self._yawns[0] < horizon:
            self._yawns.popleft()
        return len(self._yawns)

    def frequent(self, t: float) -> bool:
        return self.recent(t) >= self._t.yawn_caution_count
