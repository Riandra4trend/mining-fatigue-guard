"""PERCLOS: the share of time the eyes are at least 80 percent closed over a sliding window.

Time weighted rather than frame counted, so a camera that drops frames or changes rate does not bias the value. Each
sample covers the interval until the next one (capped, so a long gap does not count as one huge sample), frames
without a usable face count for nothing, and the value is withheld until the window holds enough valid time.
"""

from __future__ import annotations

from collections import deque

MAX_SAMPLE_GAP_S = 0.5


class PerclosWindow:
    def __init__(self, window_s: float, min_coverage: float) -> None:
        self._window = window_s
        self._min_valid = window_s * min_coverage
        self._segments: deque[list[float]] = deque()
        self._valid = 0.0
        self._closed = 0.0
        self._last: tuple[float, bool | None] | None = None

    def reconfigure(self, window_s: float, min_coverage: float) -> None:
        """A new window length keeps the samples already held; a shorter one drops the oldest on the next sample."""
        self._window = window_s
        self._min_valid = window_s * min_coverage

    def add(self, t: float, closed: bool | None) -> None:
        if self._last is not None:
            last_t, last_closed = self._last
            span = min(max(0.0, t - last_t), MAX_SAMPLE_GAP_S)
            if last_closed is not None and span > 0.0:
                self._segments.append([last_t, span, 1.0 if last_closed else 0.0])
                self._valid += span
                self._closed += span if last_closed else 0.0
        self._last = (t, closed)
        self._evict(t)

    def _evict(self, now: float) -> None:
        start = now - self._window
        while self._segments:
            segment = self._segments[0]
            seg_start, span, closed = segment
            if seg_start + span <= start:
                self._segments.popleft()
                self._valid -= span
                self._closed -= span * closed
            elif seg_start < start:
                cut = start - seg_start
                segment[0], segment[1] = start, span - cut
                self._valid -= cut
                self._closed -= cut * closed
                break
            else:
                break

    def value(self) -> float | None:
        if self._valid < self._min_valid or self._valid <= 0.0:
            return None
        return max(0.0, min(1.0, self._closed / self._valid))

    def valid_seconds(self) -> float:
        return self._valid
