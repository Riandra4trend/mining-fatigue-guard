"""Synthetic operator behaviour on a timeline: the face states behind the synthetic landmark stream.

Everyday behaviour is random (Poisson blinks, mirror glances, radio talk, the odd yawn or hand in front of the face)
and drawn around injected episodes (microsleeps, looking down, nodding, a phone in the hand), which carry their ground
truth so the evaluation can measure detection latency against the moment the eyes actually closed.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from enum import StrEnum

import numpy as np

BLINK_CLOSE_SHARE, BLINK_SHUT_SHARE = 0.3, 0.3
SLEEP_CLOSE_S, SLEEP_OPEN_S = 0.15, 0.25
CLOSED_OPENNESS = 0.2
YAWN_RAMP_S, YAWN_SQUINT = 1.0, 0.45
TURN_S, LOOK_DOWN_RAMP_S = 0.25, 0.4
PHONE_YAW_DEG, PHONE_VISIBLE_LEVEL = 6.0, 0.5
NOD_DELAY_S, NOD_DROP_S, NOD_RECOVER_S = 0.2, 0.35, 0.3
LID_DROP_PER_DEG, MAX_LID_DROP = 0.5 / 40.0, 0.5
SWAY_TAU_S = 3.0
GAP_S = 0.4


class Act(StrEnum):
    BLINK = "blink"
    SLOW_BLINK = "slow_blink"
    MICROSLEEP = "microsleep"
    YAWN = "yawn"
    GLANCE = "glance"
    LOOK_DOWN = "look_down"
    TALK = "talk"
    OCCLUSION = "occlusion"
    PHONE = "phone"


@dataclass(frozen=True, slots=True)
class Activity:
    act: Act
    start: float
    duration: float
    amplitude: float = 0.0
    nod: bool = False

    @property
    def end(self) -> float:
        extra = SLEEP_CLOSE_S + SLEEP_OPEN_S if self.act == Act.MICROSLEEP else 0.0
        return self.start + self.duration + extra

    @property
    def closure_onset(self) -> float:
        """When the eyes first reach 80 percent closure: the ground truth a detector is timed against."""
        closing = SLEEP_CLOSE_S if self.act == Act.MICROSLEEP else BLINK_CLOSE_SHARE * self.duration
        return self.start + closing * (1.0 - CLOSED_OPENNESS)


@dataclass(frozen=True, slots=True)
class FaceState:
    visible: bool
    pitch: float
    yaw: float
    eye_openness: float
    mouth_open: float
    phone: bool = False


@dataclass(frozen=True, slots=True)
class BehaviourProfile:
    blink_rate_per_min: float = 16.0
    blink_s: tuple[float, float] = (0.12, 0.35)
    slow_blink_share: float = 0.05
    slow_blink_s: tuple[float, float] = (0.5, 0.85)
    glance_rate_per_min: float = 2.0
    yawn_rate_per_hour: float = 2.0
    talk_rate_per_min: float = 0.6
    occlusion_rate_per_hour: float = 2.0
    sway_deg: float = 2.0


def _ramp(x: float, length: float) -> float:
    return min(1.0, max(0.0, x / length)) if length > 0 else 1.0


def _envelope(t: float, start: float, end: float, rise: float, fall: float) -> float:
    return min(_ramp(t - start, rise), _ramp(end - t, fall))


def _blink_openness(rel: float, duration: float) -> float:
    close, shut = BLINK_CLOSE_SHARE * duration, BLINK_SHUT_SHARE * duration
    if rel < close:
        return 1.0 - rel / close
    if rel < close + shut:
        return 0.0
    return min(1.0, (rel - close - shut) / max(1e-6, duration - close - shut))


class Behaviour:
    """Answers "what does the face do at time t" for non-decreasing t, with a slow random head sway."""

    def __init__(self, activities: list[Activity], profile: BehaviourProfile, seed: int) -> None:
        self.activities = sorted(activities, key=lambda activity: activity.start)
        self._profile = profile
        self._rng = np.random.default_rng(seed)
        self._index = 0
        self._sway = [0.0, 0.0]
        self._last_t: float | None = None

    def _advance_sway(self, t: float) -> None:
        dt = 0.0 if self._last_t is None else max(0.0, t - self._last_t)
        self._last_t = t
        keep = math.exp(-dt / SWAY_TAU_S)
        spread = self._profile.sway_deg * math.sqrt(max(0.0, 1.0 - keep * keep))
        self._sway = [value * keep + spread * float(self._rng.standard_normal()) for value in self._sway]

    def inject(self, activities: list[Activity]) -> None:
        """Adds activities later in the stream, dropping the everyday ones that have not started and would overlap
        them, so a scenario can schedule episodes while the stream runs (the demo's live part)."""

        def keep(mine: Activity) -> bool:
            if self._last_t is not None and mine.start <= self._last_t:
                return True
            return all(mine.start >= new.end + GAP_S or new.start >= mine.end + GAP_S for new in activities)

        upcoming = [activity for activity in self.activities[self._index :] if keep(activity)]
        self.activities = self.activities[: self._index] + sorted(
            [*upcoming, *activities], key=lambda activity: activity.start
        )

    def _active(self, t: float) -> Activity | None:
        while self._index < len(self.activities) and self.activities[self._index].end <= t:
            self._index += 1
        if self._index < len(self.activities) and self.activities[self._index].start <= t:
            return self.activities[self._index]
        return None

    def state_at(self, t: float) -> FaceState:
        self._advance_sway(t)
        pitch, yaw = self._sway
        openness, mouth, visible, phone = 1.0, 0.0, True, False
        act = self._active(t)
        if act is not None:
            rel = t - act.start
            if act.act in (Act.BLINK, Act.SLOW_BLINK):
                openness = _blink_openness(rel, act.duration)
            elif act.act == Act.MICROSLEEP:
                openness = 1.0 - _envelope(t, act.start, act.end, SLEEP_CLOSE_S, SLEEP_OPEN_S)
                shut_end = act.start + SLEEP_CLOSE_S + act.duration
                drop_rise = NOD_DROP_S if act.nod else act.duration
                pitch -= act.amplitude * _envelope(
                    t, act.start + NOD_DELAY_S, shut_end + NOD_RECOVER_S, drop_rise, NOD_RECOVER_S
                )
            elif act.act == Act.YAWN:
                level = _envelope(t, act.start, act.end, YAWN_RAMP_S, YAWN_RAMP_S)
                mouth, openness, pitch = act.amplitude * level, 1.0 - YAWN_SQUINT * level, pitch + 6.0 * level
            elif act.act == Act.GLANCE:
                yaw += act.amplitude * _envelope(t, act.start, act.end, TURN_S, TURN_S)
            elif act.act == Act.LOOK_DOWN:
                pitch -= act.amplitude * _envelope(t, act.start, act.end, LOOK_DOWN_RAMP_S, LOOK_DOWN_RAMP_S)
            elif act.act == Act.TALK:
                mouth = 0.12 + 0.1 * abs(math.sin(2.0 * math.pi * 2.5 * rel))
            elif act.act == Act.PHONE:
                level = _envelope(t, act.start, act.end, LOOK_DOWN_RAMP_S, LOOK_DOWN_RAMP_S)
                pitch, yaw = pitch - act.amplitude * level, yaw + PHONE_YAW_DEG * level
                phone = level >= PHONE_VISIBLE_LEVEL
            else:
                visible = False
        openness *= 1.0 - min(MAX_LID_DROP, max(0.0, -pitch) * LID_DROP_PER_DEG)
        return FaceState(visible, pitch, yaw, max(0.0, openness), mouth, phone)
