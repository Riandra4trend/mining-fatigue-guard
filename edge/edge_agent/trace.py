"""A short rolling record of eye closure and head angles, attached to fatigue events instead of video.

Sampled on a fixed 5 Hz grid for the last 12 seconds: enough for a supervisor to see a two-second eye closure and the
head drop that came with it, and small enough (about 60 numbers per signal) to travel over a weak pit link. Each
sample carries its own offset from the event, so a dropped camera frame shows as a gap, not as a shifted time axis.
"""

from __future__ import annotations

from collections import deque

from guard_contracts.events import SignalTrace

TRACE_HZ = 5.0
TRACE_SECONDS = 12.0
GRID_TOLERANCE_S = 1e-6

Sample = tuple[float, float | None, float | None, float | None]


def _round(value: float | None, digits: int) -> float | None:
    return None if value is None else round(value, digits)


class TraceBuffer:
    def __init__(self, hz: float = TRACE_HZ, seconds: float = TRACE_SECONDS) -> None:
        self._period = 1.0 / hz
        self._hz = hz
        self._samples: deque[Sample] = deque(maxlen=int(hz * seconds))
        self._next_t: float | None = None

    def add(self, t: float, closure: float | None, pitch_rel: float | None, yaw_rel: float | None) -> None:
        if self._next_t is not None and t + GRID_TOLERANCE_S < self._next_t:
            return
        self._next_t = (t if self._next_t is None else self._next_t) + self._period
        while self._next_t <= t + GRID_TOLERANCE_S:
            self._next_t += self._period
        self._samples.append((t, _round(closure, 3), _round(pitch_rel, 1), _round(yaw_rel, 1)))

    def snapshot(self, at_t: float) -> SignalTrace | None:
        if not self._samples:
            return None
        return SignalTrace(
            hz=self._hz,
            start_offset_s=round(min(0.0, self._samples[0][0] - at_t), 2),
            offsets_s=[round(min(0.0, sample[0] - at_t), 2) for sample in self._samples],
            closure=[sample[1] for sample in self._samples],
            pitch_deg=[sample[2] for sample in self._samples],
            yaw_deg=[sample[3] for sample in self._samples],
        )
