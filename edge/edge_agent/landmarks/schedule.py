"""Draws everyday operator behaviour around injected episodes, never overlapping them."""

from __future__ import annotations

import bisect
from collections.abc import Callable

import numpy as np

from .behaviour import GAP_S, TURN_S, Act, Activity, BehaviourProfile

SECONDS_PER_MINUTE = 60.0
SECONDS_PER_HOUR = 3600.0


class _Timeline:
    def __init__(self) -> None:
        self._spans: list[tuple[float, float]] = []

    def free(self, start: float, end: float) -> bool:
        index = bisect.bisect_left(self._spans, (start, end))
        before = self._spans[index - 1] if index > 0 else None
        after = self._spans[index] if index < len(self._spans) else None
        return (before is None or before[1] + GAP_S <= start) and (after is None or end + GAP_S <= after[0])

    def take(self, start: float, end: float) -> None:
        bisect.insort(self._spans, (start, end))


def _arrivals(rate_per_s: float, duration_s: float, rng: np.random.Generator) -> list[float]:
    if rate_per_s <= 0.0:
        return []
    times: list[float] = []
    t = float(rng.exponential(1.0 / rate_per_s))
    while t < duration_s:
        times.append(t)
        t += float(rng.exponential(1.0 / rate_per_s))
    return times


def schedule(
    profile: BehaviourProfile, duration_s: float, rng: np.random.Generator, injected: list[Activity]
) -> list[Activity]:
    timeline = _Timeline()
    activities: list[Activity] = []
    for activity in injected:
        timeline.take(activity.start, activity.end)
        activities.append(activity)

    def place(rate_per_s: float, make: Callable[[float], Activity]) -> None:
        for start in _arrivals(rate_per_s, duration_s, rng):
            activity = make(start)
            if activity.end < duration_s and timeline.free(activity.start, activity.end):
                timeline.take(activity.start, activity.end)
                activities.append(activity)

    def uniform(bounds: tuple[float, float]) -> float:
        return float(rng.uniform(*bounds))

    place(profile.occlusion_rate_per_hour / SECONDS_PER_HOUR, lambda s: Activity(Act.OCCLUSION, s, uniform((0.6, 2.0))))
    place(
        profile.yawn_rate_per_hour / SECONDS_PER_HOUR,
        lambda s: Activity(Act.YAWN, s, uniform((3.5, 6.0)), amplitude=uniform((0.75, 1.0))),
    )
    place(
        profile.glance_rate_per_min / SECONDS_PER_MINUTE,
        lambda s: Activity(
            Act.GLANCE,
            s,
            uniform((0.3, 0.9)) + 2 * TURN_S,
            amplitude=float(rng.choice([-1.0, 1.0])) * uniform((35, 50)),
        ),
    )
    place(profile.talk_rate_per_min / SECONDS_PER_MINUTE, lambda s: Activity(Act.TALK, s, uniform((1.0, 4.0))))

    def blink(start: float) -> Activity:
        slow = float(rng.random()) < profile.slow_blink_share
        return Activity(
            Act.SLOW_BLINK if slow else Act.BLINK, start, uniform(profile.slow_blink_s if slow else profile.blink_s)
        )

    place(profile.blink_rate_per_min / SECONDS_PER_MINUTE, blink)
    return sorted(activities, key=lambda activity: activity.start)
