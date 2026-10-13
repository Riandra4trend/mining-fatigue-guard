"""Zone membership, speed limits, harsh braking with grade correction and stops in no-stop zones."""

from __future__ import annotations

import math

from edge_agent.compliance.engine import ComplianceEngine
from edge_agent.compliance.rules import HarshMotionRule, NoStopRule, OverspeedRule, TelemetrySample
from edge_agent.compliance.zones import ZoneState, ZoneTracker
from guard_contracts.config import ComplianceThresholds
from guard_contracts.demo_site import DEMO_SITE, RAMP_BOTTOM, RAMP_TOP, SIMPANG
from guard_contracts.enums import EventKind, EventType
from guard_contracts.geometry import heading_deg, to_latlon

HZ = 5.0
RAMP_HEADING = heading_deg(RAMP_BOTTOM, RAMP_TOP)
FLAT = ZoneState((), 40.0, None, None, 0.0, True)


def sample(
    t: float,
    speed: float,
    accel: float = 0.0,
    point: tuple[float, float] = SIMPANG,
    accuracy: float = 3.0,
    heading: float = 90.0,
) -> TelemetrySample:
    lat, lon = to_latlon(point[0], point[1], DEMO_SITE.origin_lat, DEMO_SITE.origin_lon)
    return TelemetrySample(t, lat, lon, accuracy, speed, heading, accel)


def ramp_point(share: float) -> tuple[float, float]:
    return (
        RAMP_BOTTOM[0] + share * (RAMP_TOP[0] - RAMP_BOTTOM[0]),
        RAMP_BOTTOM[1] + share * (RAMP_TOP[1] - RAMP_BOTTOM[1]),
    )


def test_entering_a_zone_applies_its_limit_at_the_line_and_leaving_needs_the_buffer() -> None:
    tracker = ZoneTracker(DEMO_SITE, ComplianceThresholds(zone_buffer_m=5.0))
    x0 = SIMPANG[0] - 30.0
    inside = tracker.update((x0 + 1.0, SIMPANG[1]), 3.0, 90.0)
    near_outside = tracker.update((x0 - 3.0, SIMPANG[1]), 3.0, 90.0)
    far_outside = tracker.update((x0 - 6.0, SIMPANG[1]), 3.0, 90.0)
    assert inside.zone_ids == ("simpang-3",) and inside.limit_kmh == 25
    assert near_outside.zone_ids == ("simpang-3",)
    assert far_outside.zone_ids == () and far_outside.limit_kmh == 40


def test_a_poor_gnss_fix_holds_zone_membership_instead_of_guessing() -> None:
    tracker = ZoneTracker(DEMO_SITE, ComplianceThresholds(max_position_accuracy_m=15.0))
    tracker.update(SIMPANG, 3.0, 90.0)
    held = tracker.update((SIMPANG[0] - 200.0, SIMPANG[1]), 25.0, 90.0)
    assert held.zone_ids == ("simpang-3",) and not held.position_trusted


def test_the_ramp_grade_is_signed_by_the_direction_of_travel() -> None:
    tracker = ZoneTracker(DEMO_SITE, ComplianceThresholds())
    up = tracker.update(ramp_point(0.5), 3.0, RAMP_HEADING)
    down = tracker.update(ramp_point(0.5), 3.0, (RAMP_HEADING + 180.0) % 360.0)
    assert math.isclose(up.grade, 0.10, abs_tol=1e-3) and math.isclose(down.grade, -0.10, abs_tol=1e-3)


def test_overspeed_needs_the_tolerance_and_the_minimum_duration_and_clears_with_hysteresis() -> None:
    rule = OverspeedRule(ComplianceThresholds(overspeed_tolerance_kmh=3, overspeed_min_s=3, overspeed_clear_s=3))
    changes = []
    speeds = [43.0] * 30 + [46.0] * 30 + [41.0] * 30 + [39.0] * 20
    for index, speed in enumerate(speeds):
        change = rule.update(sample(index / HZ, speed), FLAT)
        if change is not None:
            changes.append((index / HZ, change.active))
    assert [active for _, active in changes] == [True, False]
    assert changes[0][0] >= (30 + 15 - 1) / HZ
    assert changes[1][0] >= (90 + 15 - 1) / HZ


def test_the_engine_turns_repeated_overspeeding_into_one_episode() -> None:
    engine = ComplianceEngine(DEMO_SITE, ComplianceThresholds(episode_cooldown_s=60), lambda: "ep-1")
    events = []
    t = 0.0
    for speeds in ([50.0] * 30 + [30.0] * 30, [50.0] * 30 + [30.0] * 30):
        for speed in speeds:
            for episode, _ in engine.update(sample(t, speed, point=(700.0, 900.0))).episodes:
                events.append(episode)
            t += 1 / HZ
    assert [event.type for event in events] == [
        EventType.EPISODE_OPENED,
        EventType.EPISODE_CLEARED,
        EventType.EPISODE_UPDATED,
        EventType.EPISODE_CLEARED,
    ]
    assert events[2].occurrences == 2 and {event.episode_id for event in events} == {"ep-1"}


def descent(rule: HarshMotionRule, braking_g: float, grade: float) -> list[EventKind]:
    zones = ZoneState(("ramp-r1",), 20.0, None, None, grade, True)
    kinds = []
    speed = 24.0
    for index in range(60):
        t = index / HZ
        braking = 10 <= index < 25
        accel = (-braking_g if braking else 0.0) + math.sin(math.atan(grade))
        speed -= braking_g * 9.81 * 3.6 / HZ if braking else 0.0
        record = rule.update(TelemetrySample(t, 0.0, 0.0, 3.0, max(speed, 0.0), 0.0, accel), zones)
        if record is not None:
            kinds.append(record.kind)
    return kinds


def test_braking_down_a_ramp_is_not_harsh_once_the_grade_is_removed() -> None:
    thresholds = ComplianceThresholds(harsh_brake_g=0.2)
    assert descent(HarshMotionRule(thresholds), braking_g=0.12, grade=-0.10) == []
    raw_reading = 0.12 + math.sin(math.atan(0.10))
    assert raw_reading > thresholds.harsh_brake_g


def test_real_harsh_braking_is_recorded_once_with_its_peak() -> None:
    kinds = descent(HarshMotionRule(ComplianceThresholds(harsh_brake_g=0.2)), braking_g=0.35, grade=0.0)
    assert kinds == [EventKind.HARSH_BRAKING]


def test_a_bump_that_does_not_change_speed_is_not_harsh_braking() -> None:
    rule = HarshMotionRule(ComplianceThresholds(harsh_brake_g=0.2))
    records = [
        rule.update(TelemetrySample(index / HZ, 0, 0, 3, 30.0, 0, -0.5 if 10 <= index < 14 else 0.0), FLAT)
        for index in range(40)
    ]
    assert all(record is None for record in records)


def test_stopping_on_the_ramp_raises_after_the_minimum_time_and_clears_when_moving() -> None:
    rule = NoStopRule(ComplianceThresholds(no_stop_min_s=20, stop_speed_kmh=2, moving_speed_kmh=5))
    zones = ZoneState(("ramp-r1",), 20.0, DEMO_SITE.zones[0], DEMO_SITE.zones[0], 0.1, True)
    changes = []
    for index, speed in enumerate([0.0] * 120 + [8.0] * 5):
        change = rule.update(sample(index / HZ, speed), zones)
        if change is not None:
            changes.append((index / HZ, change.active))
    assert changes[0] == (20.0, True)
    assert changes[1][1] is False


def test_stopping_outside_a_no_stop_zone_is_fine() -> None:
    rule = NoStopRule(ComplianceThresholds(no_stop_min_s=20))
    assert all(rule.update(sample(index / HZ, 0.0), FLAT) is None for index in range(300))
