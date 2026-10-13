"""The whole cab pipeline on synthetic streams: calibration, alarms, episodes, compliance events and the cab output."""

from __future__ import annotations

import pytest
from edge_support import Factory, run, stream

from edge_agent.alarm.output import BEACON_PIN, BUZZER_PIN
from edge_agent.compliance.rules import TelemetrySample
from edge_agent.landmarks.behaviour import Act, Activity, BehaviourProfile
from edge_agent.landmarks.face_model import FaceShape
from edge_agent.landmarks.synthetic import OperatorFace
from guard_contracts.config import EdgeConfig, FatigueThresholds
from guard_contracts.demo_site import DEMO_SITE, RAMP_BOTTOM, RAMP_TOP
from guard_contracts.enums import AlarmLevel, CalibrationStatus, EventKind, EventType, OperatorState
from guard_contracts.geometry import heading_deg, to_latlon


def test_a_microsleep_sounds_the_cab_and_raises_one_alert_within_a_second(make_pipeline: Factory) -> None:
    pipeline, events, output = make_pipeline()
    microsleep = Activity(Act.MICROSLEEP, 60.0, 1.8, amplitude=6.0)
    run(pipeline, stream([microsleep], 100.0))
    opened = [event for event in events if event.type == EventType.EPISODE_OPENED]
    assert [event.kind for event in opened] == [EventKind.MICROSLEEP]
    latency = (opened[0].occurred_at - pipeline._events.wall(microsleep.closure_onset)).total_seconds()
    assert 0.5 <= latency <= 0.65
    assert (BUZZER_PIN, True) in output.writes and output.writes[-2:] == [(BUZZER_PIN, False), (BEACON_PIN, False)]
    assert opened[0].trace is not None and max(v or 0 for v in opened[0].trace.closure) > 0.9
    assert events[-1].type == EventType.EPISODE_CLEARED
    assert events[-1].metrics["peak_closed_s"] == pytest.approx(1.8 + 0.03, abs=0.12)


def test_normal_driving_with_blinks_glances_and_talk_raises_nothing(make_pipeline: Factory) -> None:
    pipeline, events, output = make_pipeline()
    run(pipeline, stream([], 240.0, profile=BehaviourProfile(glance_rate_per_min=4, talk_rate_per_min=2)))
    assert pipeline.calibration_status == CalibrationStatus.CALIBRATED
    assert events == [] and output.writes == []
    assert pipeline.state == OperatorState.NORMAL


def test_microsleeps_a_minute_apart_stay_one_episode_with_a_count(make_pipeline: Factory) -> None:
    pipeline, events, _ = make_pipeline()
    injected = [Activity(Act.MICROSLEEP, start, 1.0, amplitude=5.0) for start in (60.0, 80.0, 110.0)]
    run(pipeline, stream(injected, 160.0))
    alerts = {event.episode_id for event in events}
    assert len(alerts) == 1
    assert max(event.occurrences for event in events) == 3


def test_a_narrow_eyed_operator_does_not_trigger_false_alarms(make_pipeline: Factory) -> None:
    pipeline, events, _ = make_pipeline()
    narrow = OperatorFace(shape=FaceShape(eye_open_gap_mm=6.0), noise_px=0.6)
    run(pipeline, stream([], 180.0, face=narrow))
    assert pipeline.baseline.open_ear < 0.22
    assert [event for event in events if event.kind == EventKind.MICROSLEEP] == []


def test_a_microsleep_during_calibration_still_sounds_the_cab_on_the_population_baseline(
    make_pipeline: Factory,
) -> None:
    pipeline, events, output = make_pipeline()
    run(pipeline, stream([Activity(Act.MICROSLEEP, 10.0, 2.0, amplitude=0.0)], 20.0))
    assert pipeline.calibration_status == CalibrationStatus.PENDING
    assert [event.kind for event in events if event.type == EventType.EPISODE_OPENED] == [EventKind.MICROSLEEP]
    assert (BUZZER_PIN, True) in output.writes


def test_a_drowsy_calibration_is_flagged_and_the_stored_baseline_is_kept(make_pipeline: Factory) -> None:
    first, _, _ = make_pipeline()
    run(first, stream([], 40.0))
    stored = first.baseline
    second, events, _ = make_pipeline()
    second._calibration._baselines.put(stored)
    run(second, stream([], 40.0, face=OperatorFace(shape=FaceShape(eye_open_gap_mm=6.0))))
    assert second.calibration_status == CalibrationStatus.SUSPECT
    assert second.baseline.open_ear == pytest.approx(stored.open_ear)
    assert [event.kind for event in events] == [EventKind.CALIBRATION_SUSPECT]


def test_ramp_telemetry_produces_overspeed_and_no_stop_episodes_with_position(make_pipeline: Factory) -> None:
    pipeline, events, _ = make_pipeline()
    heading = (heading_deg(RAMP_BOTTOM, RAMP_TOP) + 180.0) % 360.0
    middle = ((RAMP_BOTTOM[0] + RAMP_TOP[0]) / 2, (RAMP_BOTTOM[1] + RAMP_TOP[1]) / 2)
    lat, lon = to_latlon(middle[0], middle[1], DEMO_SITE.origin_lat, DEMO_SITE.origin_lon)
    speeds = [30.0] * 50 + [0.0] * 150 + [10.0] * 10
    for index, speed in enumerate(speeds):
        pipeline.on_telemetry(TelemetrySample(index / 5.0, lat, lon, 3.0, speed, heading, -0.1))
    kinds = [(event.kind, event.type) for event in events]
    assert (EventKind.OVERSPEED, EventType.EPISODE_OPENED) in kinds
    assert (EventKind.NO_STOP_ZONE_STOP, EventType.EPISODE_OPENED) in kinds
    assert all(event.zone_id == "ramp-r1" and event.position is not None for event in events)


def test_new_thresholds_apply_live_and_the_heartbeat_reports_the_version(make_pipeline: Factory) -> None:
    pipeline, _, _ = make_pipeline()
    run(pipeline, stream([], 35.0))
    stricter = EdgeConfig(version=9, site=DEMO_SITE, fatigue=FatigueThresholds(microsleep_s=1.0))
    baseline = pipeline.baseline
    pipeline.apply_config(stricter)
    beat = pipeline.heartbeat(pipeline._events.wall(35.0), 35.0)
    assert beat.config_version == 9 and pipeline.baseline == baseline
    assert pipeline.level == AlarmLevel.NORMAL
