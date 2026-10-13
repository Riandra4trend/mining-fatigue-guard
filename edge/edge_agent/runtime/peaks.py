"""The worst values seen during a fatigue episode, so the control room sees how bad it got, not just how it began.

An event is emitted the moment a condition qualifies (a microsleep after 0.5 s of closed eyes), so its own reading
understates the episode. The peaks travel with every later event of the episode, up to the one that clears it.
"""

from __future__ import annotations

from ..fatigue.monitor import FatigueTick
from ..objects.phone import PhoneState

PEAK_CLOSED_S = "peak_closed_s"
PEAK_PITCH_DROP = "peak_pitch_drop_deg"
PEAK_OFF_ROAD_S = "peak_off_road_s"
PEAK_PERCLOS = "peak_perclos"
PEAK_PHONE_S = "peak_phone_s"


class EpisodePeaks:
    def __init__(self) -> None:
        self.values: dict[str, float] = {}

    def reset(self) -> None:
        self.values = {}

    def _raise(self, key: str, value: float) -> None:
        if value > self.values.get(key, float("-inf")):
            self.values[key] = round(value, 3)

    def update(self, tick: FatigueTick, phone: PhoneState) -> None:
        self._raise(PEAK_CLOSED_S, tick.closed_for)
        self._raise(PEAK_OFF_ROAD_S, tick.off_road_for)
        if tick.pitch_rel is not None:
            self._raise(PEAK_PITCH_DROP, -tick.pitch_rel)
        if tick.perclos is not None:
            self._raise(PEAK_PERCLOS, tick.perclos)
        if phone.active:
            self._raise(PEAK_PHONE_S, phone.active_for)
