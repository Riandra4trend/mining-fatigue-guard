"""The synthetic fleet: reproducible scenarios, believable driving and behaviour that does what it claims."""

from __future__ import annotations

from collections import Counter
from datetime import UTC, datetime
from pathlib import Path

import httpx
import numpy as np

from edge_agent.compliance.engine import ComplianceEngine
from edge_agent.landmarks.behaviour import Behaviour, BehaviourProfile
from fleet_sim.clock import SimClock
from fleet_sim.evaluate import EvaluationOptions, run_evaluation
from fleet_sim.fleet import Cadence, Fleet
from fleet_sim.operators import drowsy_spell
from fleet_sim.report import END, START
from fleet_sim.routes import DrivingScript, TruckDrive
from fleet_sim.scenario import CAMERA_FAULT, DROWSY, LATE_LINK, LIVE_PHONE, PHONE_USERS, demo_plans
from fleet_sim.truck import SimTruck
from guard_contracts.config import ComplianceThresholds, EdgeConfig
from guard_contracts.demo_site import DEMO_SITE
from guard_contracts.enums import EventKind, EventType
from guard_contracts.events import EdgeEvent


def test_the_demo_scenario_is_reproducible_and_uses_distinct_operators() -> None:
    first, second = demo_plans(10, 7200.0), demo_plans(10, 7200.0)
    assert first == second
    assert len({plan.operator.person_id for plan in first}) == 10
    assert first[LATE_LINK].coverage_gaps and all(first[index].behaviour.microsleeps for index in DROWSY)
    assert all(first[index].behaviour.phone_uses for index in PHONE_USERS)
    assert first[LIVE_PHONE].live.operator.phone_uses and first[CAMERA_FAULT].live.operator.camera_faults


def test_the_live_script_starts_when_the_fleet_goes_live_however_long_the_backfill_took() -> None:
    clock = SimClock(datetime(2026, 10, 13, 20, 0, tzinfo=UTC))
    plan = demo_plans(10, 60.0)[3]
    seen: list[EdgeEvent] = []
    truck = SimTruck(
        plan,
        EdgeConfig(version=1, site=DEMO_SITE),
        clock,
        600.0,
        httpx.MockTransport(lambda request: httpx.Response(503)),
        "http://central.test",
        "device-token",
        on_event=seen.append,
    )
    fleet = Fleet([truck], clock)
    cadence = Cadence(step_s=1.0, deliver_s=3600.0, heartbeat_s=None)
    fleet.run_fast(150.0, cadence)
    assert not [event for event in seen if event.type == EventType.EPISODE_OPENED]
    truck.go_live()
    fleet.run_fast(260.0, cadence)
    opened = [event for event in seen if event.type == EventType.EPISODE_OPENED]
    assert len(opened) == 1 and set(opened[0].causes) <= {EventKind.MICROSLEEP, EventKind.HEAD_NOD}
    assert 150.0 + 45.0 <= (opened[0].occurred_at - clock.origin).total_seconds() <= 150.0 + 47.0


def drive(script: DrivingScript, seconds: float) -> Counter[tuple[str, str]]:
    engine = ComplianceEngine(DEMO_SITE, ComplianceThresholds(), lambda: "ep")
    seen: Counter[tuple[str, str]] = Counter()
    for sample in TruckDrive(script, seed=3).samples(seconds):
        result = engine.update(sample)
        seen.update((episode.kind.value, episode.type.value) for episode, _ in result.episodes)
        seen.update((record.kind.value, "record") for record in result.records)
    return seen


def test_a_careful_driver_completes_cycles_without_a_single_compliance_event() -> None:
    assert drive(DrivingScript("crusher"), 3600.0) == Counter()


def test_scripted_moments_produce_exactly_the_matching_events() -> None:
    seen = drive(
        DrivingScript("dump", speeding=[(600.0, 40.0)], harsh_brakes=[900.0], ramp_stops=[(1500.0, 40.0)]), 3600.0
    )
    assert seen[(EventKind.OVERSPEED.value, EventType.EPISODE_OPENED.value)] == 1
    assert seen[(EventKind.HARSH_BRAKING.value, "record")] == 1
    assert seen[(EventKind.NO_STOP_ZONE_STOP.value, EventType.EPISODE_OPENED.value)] == 1


def test_a_drowsy_spell_closes_the_eyes_for_more_than_the_perclos_caution_share() -> None:
    rng = np.random.default_rng(1)
    behaviour = Behaviour(drowsy_spell(10.0, 120.0, rng), BehaviourProfile(sway_deg=0.0), seed=1)
    closed = [behaviour.state_at(10.0 + i / 15).eye_openness <= 0.2 for i in range(60 * 15)]
    assert sum(closed) / len(closed) > 0.15


def test_the_evaluation_writes_its_block_and_finds_every_injected_microsleep(tmp_path: Path) -> None:
    status = tmp_path / "status.md"
    status.write_text(f"# Status\n\n{START}\nPREVIOUS-BLOCK\n{END}\n\nAfter\n", encoding="utf-8")
    tally = run_evaluation(EvaluationOptions(operators=2, episodes=3, normal_minutes=3.0, write=status))
    text = status.read_text(encoding="utf-8")
    assert tally.detected == tally.episodes == 6
    assert all(0.45 <= latency <= 0.75 for latency in tally.latencies)
    assert tally.phone_detected == tally.phone_episodes == 6
    assert all(0.8 <= delay <= 2.5 for delay in tally.phone_delays)
    assert tally.false_microsleeps == tally.false_phone == 0
    assert "PREVIOUS-BLOCK" not in text and text.endswith("After\n") and "Synthetic data only" in text
    assert "| Phone use detected | 6 of 6 |" in text
