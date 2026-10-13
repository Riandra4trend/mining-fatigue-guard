"""The demo shift: which operator drives which truck, and what happens to whom and when.

Seeded, so a run is reproducible. Over the backfilled part of the shift three operators grow drowsy (drowsy spells,
then microsleeps, one with a nod), two look down at the dashboard, two pick up a phone while driving, every truck
occasionally speeds or brakes hard, one stops on the ramp and one loses coverage for a few minutes. The live part has
its own short script, timed from the moment the fleet really goes live (the backfill takes real time to compute and
is then caught up at full speed, so a time fixed in advance would pass unseen): a few fresh episodes so the control
room has something to act on, and the camera of one truck that keeps losing the operator (a loose bracket), which the
demo control room shelves.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from guard_contracts.demo_fleet import OPERATORS, TRUCKS, DemoPerson, DemoTruck

from .operators import FACE_VARIANTS, FaceVariant, OperatorScript
from .routes import DrivingScript

DROWSY = (2, 5, 8)
DISTRACTED = (1, 6)
PHONE_USERS = (6, 9)
LIVE_PHONE = 7
CAMERA_FAULT = 5
FAULT_S = 12.0
LATE_LINK = 7
LIVE_GAP = 9

Moments = list[tuple[float, float]]


def later(moments: Moments, t0: float) -> Moments:
    return [(t0 + start, length) for start, length in moments]


@dataclass(frozen=True, slots=True)
class LiveScript:
    """Moments of the live part, in seconds from the moment the fleet goes live."""

    operator: OperatorScript = field(default_factory=OperatorScript)
    speeding: Moments = field(default_factory=list)
    ramp_stops: Moments = field(default_factory=list)
    coverage_gaps: Moments = field(default_factory=list)

    def operator_at(self, t0: float) -> OperatorScript:
        script = self.operator
        return OperatorScript(
            microsleeps=[(t0 + start, length, nod) for start, length, nod in script.microsleeps],
            drowsy_spells=later(script.drowsy_spells, t0),
            look_downs=later(script.look_downs, t0),
            phone_uses=later(script.phone_uses, t0),
            camera_faults=later(script.camera_faults, t0),
        )


@dataclass(frozen=True, slots=True)
class TruckPlan:
    truck: DemoTruck
    operator: DemoPerson
    face: FaceVariant
    behaviour: OperatorScript
    driving: DrivingScript
    coverage_gaps: Moments
    seed: int
    live: LiveScript = field(default_factory=LiveScript)


def _spread(rng: np.random.Generator, start: float, end: float, count: int) -> list[float]:
    if end <= start or count <= 0:
        return []
    return sorted(float(t) for t in rng.uniform(start, end, count))


def _behaviour(index: int, backfill_s: float, rng: np.random.Generator) -> OperatorScript:
    microsleeps: list[tuple[float, float, bool]] = []
    spells: Moments = []
    looks: Moments = []
    if index in DROWSY:
        spells = [(backfill_s * share, 150.0) for share in (0.35, 0.72) if backfill_s * share > 120]
        microsleeps = [
            (t, float(rng.uniform(0.8, 2.4)), False) for t in _spread(rng, backfill_s * 0.5, backfill_s * 0.95, 2)
        ]
        if index == DROWSY[0] and backfill_s > 600:
            microsleeps.append((backfill_s * 0.8 + 300.0, 1.6, True))
    if index in DISTRACTED:
        looks = [(t, float(rng.uniform(2.6, 5.0))) for t in _spread(rng, 300.0, backfill_s, 2)]
    phones = (
        [(t, float(rng.uniform(6.0, 12.0))) for t in _spread(rng, 600.0, backfill_s, 2)] if index in PHONE_USERS else []
    )
    late_faults = [backfill_s * 0.9 + offset for offset in (0.0, 70.0, 150.0)] if backfill_s > 1800 else []
    faults = [(start, FAULT_S) for start in late_faults] if index == CAMERA_FAULT else []
    return OperatorScript(
        microsleeps=sorted(microsleeps),
        drowsy_spells=spells,
        look_downs=looks,
        phone_uses=phones,
        camera_faults=faults,
        yawn_rate_per_hour=6.0 if index in DROWSY else 1.5,
        slow_blink_share=0.12 if index in DROWSY else 0.04,
    )


def _live(index: int) -> LiveScript:
    """A nodding microsleep, a phone, a look down, a speeder, a stop on the ramp, a camera that keeps losing the
    operator and a truck out of coverage, all in the first minutes."""
    faults = [(start, FAULT_S) for start in (40.0, 160.0, 290.0, 420.0)] if index == CAMERA_FAULT else []
    return LiveScript(
        operator=OperatorScript(
            microsleeps=[(45.0, 1.9, True)] if index == 3 else [],
            look_downs=[(100.0, 4.0)] if index == 1 else [],
            phone_uses=[(75.0, 9.0)] if index == LIVE_PHONE else [],
            camera_faults=faults,
        ),
        speeding=[(15.0, 40.0)] if index == 0 else [],
        ramp_stops=[(30.0, 45.0)] if index == 6 else [],
        coverage_gaps=[(20.0, 300.0)] if index == LIVE_GAP else [],
    )


def _driving(index: int, backfill_s: float, rng: np.random.Generator) -> DrivingScript:
    hours = max(1, int(backfill_s // 3600) + 1)
    speeding = [(t, float(rng.uniform(25, 45))) for t in _spread(rng, 200.0, backfill_s, max(1, hours // 3))]
    brakes = _spread(rng, 300.0, backfill_s, max(1, hours // 2))
    stops = [(backfill_s * 0.6, 40.0)] if index == 4 else []
    if index == LATE_LINK and backfill_s > 900:
        speeding.append((backfill_s * 0.55 + 20.0, 40.0))
    return DrivingScript(
        route="crusher" if index % 2 == 0 else "dump",
        start_offset_m=float(rng.uniform(0, 1200)),
        speeding=sorted(speeding),
        harsh_brakes=brakes,
        ramp_stops=stops,
        load_s=float(rng.uniform(150, 220)),
        dump_s=float(rng.uniform(60, 90)),
    )


def demo_plans(trucks: int, backfill_s: float, seed: int = 2026) -> list[TruckPlan]:
    """``backfill_s`` is the length of the shift so far; each plan's ``live`` script starts when the fleet goes live."""
    plans: list[TruckPlan] = []
    for index in range(min(trucks, len(TRUCKS))):
        rng = np.random.default_rng(seed + index)
        gaps: Moments = [(backfill_s * 0.55, 240.0)] if index == LATE_LINK and backfill_s > 900 else []
        plans.append(
            TruckPlan(
                truck=TRUCKS[index],
                operator=OPERATORS[index],
                face=FACE_VARIANTS[index % len(FACE_VARIANTS)],
                behaviour=_behaviour(index, backfill_s, rng),
                driving=_driving(index, backfill_s, rng),
                coverage_gaps=gaps,
                seed=seed + 100 * index,
                live=_live(index),
            )
        )
    return plans
