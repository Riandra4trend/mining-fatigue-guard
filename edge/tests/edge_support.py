"""Helpers shared by the edge pipeline tests: synthetic streams with injected activities, and a frame runner."""

from __future__ import annotations

from collections.abc import Callable

import numpy as np

from edge_agent.alarm.output import GpioStubOutput
from edge_agent.landmarks.behaviour import Activity, Behaviour, BehaviourProfile
from edge_agent.landmarks.schedule import schedule
from edge_agent.landmarks.synthetic import OperatorFace, SyntheticFrameSource
from edge_agent.runtime.pipeline import EdgePipeline
from guard_contracts.events import EdgeEvent

Factory = Callable[..., tuple[EdgePipeline, list[EdgeEvent], GpioStubOutput]]
FPS = 15.0


def stream(
    injected: list[Activity],
    seconds: float,
    seed: int = 11,
    face: OperatorFace | None = None,
    profile: BehaviourProfile | None = None,
) -> SyntheticFrameSource:
    """Everyday behaviour without yawns or occlusions around the injected activities, at 15 fps."""
    profile = profile or BehaviourProfile(yawn_rate_per_hour=0, occlusion_rate_per_hour=0)
    activities = schedule(profile, seconds, np.random.default_rng(seed), injected)
    return SyntheticFrameSource(Behaviour(activities, profile, seed), face or OperatorFace(), FPS, seconds, seed)


def run(pipeline: EdgePipeline, source: SyntheticFrameSource) -> None:
    for frame in source.frames():
        pipeline.on_frame(frame)
