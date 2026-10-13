"""Synthetic operators: how each face looks to its cab camera and how the operator behaves over a shift.

Faces differ the way real ones do for a landmark model: eye opening (so the open-eye EAR runs from about 0.21 to
0.35), camera mounting angle, distance and landmark noise (glasses, vibration). Behaviour adds drowsy spells (long,
frequent blinks), microsleeps with and without a nod, glances down at the dashboard and a phone held in the hand,
at times the scenario chooses.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from edge_agent.landmarks.behaviour import Act, Activity, Behaviour, BehaviourProfile
from edge_agent.landmarks.face_model import Camera, FaceShape
from edge_agent.landmarks.schedule import schedule
from edge_agent.landmarks.synthetic import OperatorFace

SPELL_BLINK_EVERY_S = 1.6
SPELL_BLINK_S = (0.6, 0.72)


@dataclass(frozen=True, slots=True)
class FaceVariant:
    eye_gap_mm: float
    pitch_offset: float
    yaw_offset: float
    distance_mm: float
    noise_px: float

    def face(self) -> OperatorFace:
        return OperatorFace(
            shape=FaceShape(eye_open_gap_mm=self.eye_gap_mm),
            camera=Camera(distance_mm=self.distance_mm),
            pitch_offset=self.pitch_offset,
            yaw_offset=self.yaw_offset,
            noise_px=self.noise_px,
        )


FACE_VARIANTS = [
    FaceVariant(6.4, -10.0, 8.0, 470.0, 0.5),
    FaceVariant(9.0, 0.0, 0.0, 480.0, 0.4),
    FaceVariant(10.4, 6.0, -12.0, 520.0, 0.6),
    FaceVariant(7.6, -4.0, 14.0, 450.0, 0.8),
    FaceVariant(8.4, 8.0, -6.0, 500.0, 0.4),
    FaceVariant(9.6, -12.0, 4.0, 460.0, 0.7),
    FaceVariant(7.0, 2.0, -15.0, 490.0, 0.5),
    FaceVariant(10.0, -6.0, 10.0, 440.0, 0.3),
]


@dataclass(frozen=True, slots=True)
class OperatorScript:
    """Episodes injected into one operator's shift, in seconds from the start of the run."""

    microsleeps: list[tuple[float, float, bool]] = field(default_factory=list)
    drowsy_spells: list[tuple[float, float]] = field(default_factory=list)
    look_downs: list[tuple[float, float]] = field(default_factory=list)
    phone_uses: list[tuple[float, float]] = field(default_factory=list)
    camera_faults: list[tuple[float, float]] = field(default_factory=list)
    yawn_rate_per_hour: float = 2.0
    slow_blink_share: float = 0.05


def drowsy_spell(start: float, length: float, rng: np.random.Generator) -> list[Activity]:
    """Frequent long blinks, each closed for about a third of a second: PERCLOS climbs without a microsleep."""
    count = int(length / SPELL_BLINK_EVERY_S)
    return [
        Activity(
            Act.SLOW_BLINK,
            start + index * SPELL_BLINK_EVERY_S + float(rng.uniform(0.0, 0.3)),
            float(rng.uniform(*SPELL_BLINK_S)),
        )
        for index in range(count)
    ]


def injected(script: OperatorScript, rng: np.random.Generator) -> list[Activity]:
    activities = [
        Activity(
            Act.MICROSLEEP,
            start,
            duration,
            amplitude=float(rng.uniform(14, 22)) if nod else float(rng.uniform(2, 8)),
            nod=nod,
        )
        for start, duration, nod in script.microsleeps
    ]
    activities += [
        Activity(Act.LOOK_DOWN, start, duration, amplitude=float(rng.uniform(26, 34)))
        for start, duration in script.look_downs
    ]
    activities += [
        Activity(Act.PHONE, start, duration, amplitude=float(rng.uniform(10, 16)))
        for start, duration in script.phone_uses
    ]
    activities += [Activity(Act.OCCLUSION, start, duration) for start, duration in script.camera_faults]
    for start, length in script.drowsy_spells:
        activities += drowsy_spell(start, length, rng)
    return activities


def behaviour_for(script: OperatorScript, duration_s: float, seed: int) -> Behaviour:
    rng = np.random.default_rng(seed)
    profile = BehaviourProfile(
        yawn_rate_per_hour=script.yawn_rate_per_hour,
        slow_blink_share=script.slow_blink_share,
        glance_rate_per_min=2.5,
        talk_rate_per_min=0.8,
    )
    return Behaviour(schedule(profile, duration_s, rng, injected(script, rng)), profile, seed)
