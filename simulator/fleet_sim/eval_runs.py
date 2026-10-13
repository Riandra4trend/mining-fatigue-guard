"""The synthetic runs behind the evaluation: microsleep latency, phone-use delay and normal driving.

Each run drives the real cab pipeline (calibration, signals, rules, state machine, episodes) with one synthetic
operator. Ground truth comes from the injected activities, so a latency is measured against the moment the eyes
really reached 80 percent closure, or the phone really came into view.
"""

from __future__ import annotations

import random
from datetime import UTC, datetime

import numpy as np

from edge_agent.alarm.output import NullOutput
from edge_agent.landmarks.behaviour import LOOK_DOWN_RAMP_S, Act, Activity, Behaviour, BehaviourProfile
from edge_agent.landmarks.schedule import schedule
from edge_agent.landmarks.synthetic import SyntheticFrameSource, SyntheticLandmarkProvider
from edge_agent.objects.synthetic import SyntheticObjectDetector
from edge_agent.runtime.assemble import Wiring, assemble
from edge_agent.runtime.events import Identity
from edge_agent.runtime.pipeline import EdgePipeline
from edge_agent.storage.sqlite import MEMORY, connect
from guard_contracts.catalog import spec
from guard_contracts.config import EdgeConfig
from guard_contracts.demo_site import DEMO_SITE
from guard_contracts.enums import AlarmLevel, EventKind, EventType
from guard_contracts.events import EdgeEvent

from .operators import FaceVariant
from .tally import Tally
from .truck import seeded_hex

FPS = 15.0
LEAD_S = 45.0
SPACING_S = 75.0
PHONE_SPACING_S = 60.0
FIXED_EAR = 0.20
MICROSLEEP_S = 0.5
PHONE_IN_VIEW_S = LOOK_DOWN_RAMP_S / 2.0
ORIGIN = datetime(2026, 1, 5, 18, 0, tzinfo=UTC)


class FixedThreshold:
    """The textbook detector: EAR under a fixed value for 0.5 s, with no per-operator baseline."""

    def __init__(self) -> None:
        self._below_since: float | None = None
        self._fired = False

    def update(self, t: float, ear: float | None) -> bool:
        if ear is None or ear >= FIXED_EAR:
            self._below_since, self._fired = None, False
            return False
        self._below_since = t if self._below_since is None else self._below_since
        if not self._fired and t - self._below_since >= MICROSLEEP_S:
            self._fired = True
            return True
        return False


def pipeline_for(variant_index: int, events: list[EdgeEvent]) -> EdgePipeline:
    identity = Identity(f"eval-{variant_index}", f"EV-{variant_index}", f"OP-{variant_index:03d}")
    wiring = Wiring(
        rng=random.Random(variant_index),
        new_hex=seeded_hex(variant_index),
        on_event=events.append,
        detector=SyntheticObjectDetector(),
    )
    config = EdgeConfig(version=1, site=DEMO_SITE)
    return assemble(identity, config, SyntheticLandmarkProvider(), connect(MEMORY), NullOutput(), ORIGIN, wiring)


def source_for(variant: FaceVariant, injected: list[Activity], seconds: float, seed: int) -> SyntheticFrameSource:
    profile = BehaviourProfile()
    behaviour = Behaviour(schedule(profile, seconds, np.random.default_rng(seed), injected), profile, seed)
    return SyntheticFrameSource(behaviour, variant.face(), FPS, seconds, seed)


def latency_run(index: int, variant: FaceVariant, episodes: int, tally: Tally) -> None:
    rng = np.random.default_rng(1000 + index)
    sleeps = [
        Activity(
            Act.MICROSLEEP, LEAD_S + k * SPACING_S, float(rng.uniform(0.6, 2.5)), amplitude=float(rng.uniform(0, 8))
        )
        for k in range(episodes)
    ]
    pipeline, fixed = pipeline_for(index, []), FixedThreshold()
    found: dict[int, float] = {}
    cab: dict[int, float] = {}
    fixed_found: dict[int, float] = {}
    for frame in source_for(variant, sleeps, LEAD_S + episodes * SPACING_S, 2000 + index).frames():
        tick = pipeline.on_frame(frame)
        fixed_hit = fixed.update(frame.t, tick.ear)
        for number, sleep in enumerate(sleeps):
            onset = sleep.closure_onset
            if not onset <= frame.t <= sleep.end + 1.0:
                continue
            if number not in found and EventKind.MICROSLEEP in tick.conditions:
                found[number] = frame.t - onset
            if number not in cab and pipeline.level == AlarmLevel.ALARM:
                cab[number] = frame.t - onset
            if number not in fixed_found and fixed_hit:
                fixed_found[number] = frame.t - onset
    tally.episodes += len(sleeps)
    tally.detected += len(found)
    tally.fixed_detected += len(fixed_found)
    tally.latencies += list(found.values())
    tally.cab_latencies += list(cab.values())
    tally.fixed_latencies += list(fixed_found.values())


def phone_run(index: int, variant: FaceVariant, episodes: int, tally: Tally) -> None:
    rng = np.random.default_rng(4000 + index)
    uses = [
        Activity(
            Act.PHONE, LEAD_S + k * PHONE_SPACING_S, float(rng.uniform(5.0, 10.0)), amplitude=float(rng.uniform(10, 16))
        )
        for k in range(episodes)
    ]
    pipeline = pipeline_for(200 + index, [])
    found: dict[int, float] = {}
    for frame in source_for(variant, uses, LEAD_S + episodes * PHONE_SPACING_S, 5000 + index).frames():
        pipeline.on_frame(frame)
        if EventKind.PHONE_USE not in pipeline.last_conditions:
            continue
        for number, use in enumerate(uses):
            in_view = use.start + PHONE_IN_VIEW_S
            if number not in found and in_view <= frame.t <= use.end + 2.0:
                found[number] = frame.t - in_view
    tally.phone_episodes += len(uses)
    tally.phone_detected += len(found)
    tally.phone_delays += list(found.values())


def normal_run(index: int, variant: FaceVariant, minutes: float, tally: Tally) -> None:
    events: list[EdgeEvent] = []
    pipeline, fixed = pipeline_for(100 + index, events), FixedThreshold()
    previous_microsleep, previous_phone, previous_level = False, False, AlarmLevel.NORMAL
    for frame in source_for(variant, [], minutes * 60.0, 3000 + index).frames():
        tick = pipeline.on_frame(frame)
        microsleep = EventKind.MICROSLEEP in tick.conditions
        phone = EventKind.PHONE_USE in pipeline.last_conditions
        tally.false_microsleeps += int(microsleep and not previous_microsleep)
        tally.false_phone += int(phone and not previous_phone)
        tally.cab_alarms += int(pipeline.level == AlarmLevel.ALARM and previous_level != AlarmLevel.ALARM)
        tally.fixed_false += int(fixed.update(frame.t, tick.ear))
        previous_microsleep, previous_phone, previous_level = microsleep, phone, pipeline.level
    opened = [event for event in events if event.type == EventType.EPISODE_OPENED]
    tally.ack_alerts += sum(1 for event in opened if spec(event.kind).requires_ack)
    tally.advisories += sum(1 for event in opened if not spec(event.kind).requires_ack)
    tally.hours += minutes / 60.0
    tally.open_ears.append(pipeline.baseline.open_ear)
