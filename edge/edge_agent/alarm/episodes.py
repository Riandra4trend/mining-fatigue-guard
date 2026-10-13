"""Episodes: what the control room sees as one alert.

An episode opens with the first state change away from normal and closes when the channel is normal again. A new
trigger within ``cooldown_s`` of the close reopens the same episode instead of starting another, and a repeat
inside an open episode only raises its occurrence count. Only a retrigger (a fresh alarm-level condition, or a rule
firing again) counts as an occurrence: a mere caution that reopens the episode keeps the count, so it cannot make an
acknowledged alarm ring again. So a fatigued operator with three microsleeps in two
minutes is one alert that says "3 times", not three alerts: an alarm flood trains people to stop reading alarms.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass

from guard_contracts.catalog import most_severe
from guard_contracts.enums import EventKind, EventType


@dataclass(frozen=True, slots=True)
class EpisodeEvent:
    type: EventType
    episode_id: str
    kind: EventKind
    causes: tuple[EventKind, ...]
    occurrences: int
    opened_t: float
    t: float


@dataclass(slots=True)
class _Episode:
    episode_id: str
    causes: list[EventKind]
    occurrences: int
    opened_t: float
    cleared_t: float | None = None

    @property
    def kind(self) -> EventKind:
        return most_severe(self.causes)


class EpisodeTracker:
    def __init__(self, cooldown_s: float, new_id: Callable[[], str]) -> None:
        self._cooldown = cooldown_s
        self._new_id = new_id
        self._episode: _Episode | None = None

    @property
    def open_episode_id(self) -> str | None:
        episode = self._episode
        return None if episode is None or episode.cleared_t is not None else episode.episode_id

    def set_cooldown(self, cooldown_s: float) -> None:
        self._cooldown = cooldown_s

    def _event(self, event_type: EventType, t: float) -> EpisodeEvent:
        episode = self._episode
        if episode is None:
            raise RuntimeError("no episode to report")
        return EpisodeEvent(
            event_type,
            episode.episode_id,
            episode.kind,
            tuple(episode.causes),
            episode.occurrences,
            episode.opened_t,
            t,
        )

    def activate(self, t: float, causes: Sequence[EventKind], retrigger: bool = False) -> EpisodeEvent | None:
        episode = self._episode
        expired = episode is not None and episode.cleared_t is not None and t - episode.cleared_t > self._cooldown
        if episode is None or expired:
            if not causes:
                return None
            self._episode = _Episode(self._new_id(), list(dict.fromkeys(causes)), 1, t)
            return self._event(EventType.EPISODE_OPENED, t)
        new_causes = [kind for kind in dict.fromkeys(causes) if kind not in episode.causes]
        episode.causes.extend(new_causes)
        if episode.cleared_t is not None:
            episode.cleared_t = None
            episode.occurrences += 1 if retrigger else 0
            return self._event(EventType.EPISODE_UPDATED, t)
        if retrigger:
            episode.occurrences += 1
        return self._event(EventType.EPISODE_UPDATED, t) if retrigger or new_causes else None

    def clear(self, t: float) -> EpisodeEvent | None:
        episode = self._episode
        if episode is None or episode.cleared_t is not None:
            return None
        episode.cleared_t = t
        return self._event(EventType.EPISODE_CLEARED, t)
