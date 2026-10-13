"""Eye closure episodes: blinks, slow blinks and microsleeps.

An episode starts on the first frame at or above ``closed_fraction`` closure and ends on the first of
``reopen_frames`` consecutive frames below ``reopen_fraction``. The gap between the two fractions and the
consecutive-frame rule are hysteresis: one noisy landmark frame in the middle of a long closure does not split it
into two short blinks. A microsleep is raised while the eyes are still closed, as soon as the closure has lasted
``microsleep_s``, so the cab alarm does not wait for the eyes to open again.

Both ends are timed where the closure crossed its threshold, interpolated between the two frames around the crossing.
Timing them on frames instead would add up to a frame period to a duration, which at 10 fps turns a 0.45 s slow blink
into a 0.55 s "microsleep": the result would depend on the camera's frame rate.
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass

from guard_contracts.config import FatigueThresholds

from .tunable import Tunable

MAX_UNSEEN_S = 1.0
MAX_INTERPOLATION_S = 0.25
SECONDS_PER_MINUTE = 60.0

Sample = tuple[float, float]


def crossing(previous: Sample | None, t: float, closure: float, level: float) -> float:
    """When the closure passed ``level`` between the previous frame and this one; this frame's time if there is no
    recent previous frame to interpolate from."""
    if previous is None or t - previous[0] > MAX_INTERPOLATION_S or previous[1] == closure:
        return t
    share = min(1.0, max(0.0, (level - previous[1]) / (closure - previous[1])))
    return previous[0] + share * (t - previous[0])


@dataclass(frozen=True, slots=True)
class ClosureEpisode:
    start: float
    duration: float
    microsleep: bool


@dataclass(frozen=True, slots=True)
class ClosureUpdate:
    closed: bool
    closed_for: float
    microsleep: bool
    finished: ClosureEpisode | None = None


class EyeClosureTracker(Tunable):
    def __init__(self, thresholds: FatigueThresholds) -> None:
        super().__init__(thresholds)
        self._closed_since: float | None = None
        self._first_open: float | None = None
        self._open_frames = 0
        self._last_seen: float | None = None
        self._previous: Sample | None = None

    @property
    def closed_since(self) -> float | None:
        return self._closed_since

    def _finish(self, end: float) -> ClosureEpisode:
        start = self._closed_since if self._closed_since is not None else end
        duration = max(0.0, end - start)
        self._closed_since = self._first_open = self._last_seen = None
        self._open_frames = 0
        return ClosureEpisode(start=start, duration=duration, microsleep=duration >= self._t.microsleep_s)

    def update(self, t: float, closure: float | None) -> ClosureUpdate:
        if closure is None:
            if self._closed_since is not None and self._last_seen is not None and t - self._last_seen > MAX_UNSEEN_S:
                self._finish(self._last_seen)
            return self._state(t)
        self._last_seen = t
        previous, self._previous = self._previous, (t, closure)
        if self._closed_since is None:
            if closure >= self._t.closed_fraction:
                self._closed_since = crossing(previous, t, closure, self._t.closed_fraction)
            return self._state(t)
        if closure >= self._t.reopen_fraction:
            self._open_frames = 0
            self._first_open = None
            return self._state(t)
        if self._open_frames == 0:
            self._first_open = crossing(previous, t, closure, self._t.reopen_fraction)
        self._open_frames += 1
        if self._open_frames >= self._t.reopen_frames:
            end = self._first_open if self._first_open is not None else t
            return ClosureUpdate(closed=False, closed_for=0.0, microsleep=False, finished=self._finish(end))
        return self._state(t)

    def _state(self, t: float) -> ClosureUpdate:
        if self._closed_since is None:
            return ClosureUpdate(closed=False, closed_for=0.0, microsleep=False)
        end = self._first_open if self._first_open is not None else t
        closed_for = end - self._closed_since
        return ClosureUpdate(closed=True, closed_for=closed_for, microsleep=closed_for >= self._t.microsleep_s)


class BlinkStats(Tunable):
    """Blink rate and slow blinks over a sliding window; slow blinks are an early sign of drowsiness."""

    def __init__(self, thresholds: FatigueThresholds) -> None:
        super().__init__(thresholds)
        self._blinks: deque[float] = deque()
        self._slow: deque[float] = deque()

    def add(self, episode: ClosureEpisode) -> None:
        if episode.microsleep:
            return
        self._blinks.append(episode.start)
        if episode.duration >= self._t.slow_blink_s:
            self._slow.append(episode.start)

    def _trim(self, t: float) -> None:
        horizon = t - self._t.slow_blink_window_s
        for times in (self._blinks, self._slow):
            while times and times[0] < horizon:
                times.popleft()

    def slow_blinks(self, t: float) -> int:
        self._trim(t)
        return len(self._slow)

    def blinks_per_minute(self, t: float) -> float:
        self._trim(t)
        return len(self._blinks) * SECONDS_PER_MINUTE / self._t.slow_blink_window_s
