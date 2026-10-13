"""Phone use through the whole cab pipeline, and thresholds changed live without losing what the detectors saw."""

from __future__ import annotations

from edge_support import FPS, Factory, run, stream

from edge_agent.alarm.output import BUZZER_PIN
from edge_agent.landmarks.behaviour import Act, Activity
from edge_agent.landmarks.synthetic import OperatorFace
from edge_agent.objects.synthetic import SyntheticObjectDetector
from guard_contracts.config import AlarmTiming, EdgeConfig, FatigueThresholds
from guard_contracts.demo_site import DEMO_SITE
from guard_contracts.enums import EventKind, EventType


def test_a_phone_in_the_hand_while_driving_raises_one_phone_use_alert(make_pipeline: Factory) -> None:
    pipeline, events, output = make_pipeline(detector=SyntheticObjectDetector())
    phone = Activity(Act.PHONE, 60.0, 8.0, amplitude=14.0)
    run(pipeline, stream([phone], 110.0))
    opened = [event for event in events if event.type == EventType.EPISODE_OPENED]
    assert [event.kind for event in opened] == [EventKind.PHONE_USE]
    delay = (opened[0].occurred_at - pipeline._events.wall(phone.start)).total_seconds()
    assert 0.8 <= delay <= 2.5
    assert opened[0].metrics["phone_share"] >= 0.6 and opened[0].metrics["phone_score"] >= 0.55
    assert (BUZZER_PIN, True) in output.writes
    assert events[-1].type == EventType.EPISODE_CLEARED and events[-1].metrics["peak_phone_s"] >= 4.0
    assert pipeline.phone_detection


def test_occasional_false_phone_detections_in_normal_driving_raise_nothing(make_pipeline: Factory) -> None:
    pipeline, events, output = make_pipeline(detector=SyntheticObjectDetector())
    run(pipeline, stream([], 240.0, face=OperatorFace(false_phone=0.01)))
    assert events == [] and output.writes == []


def test_without_a_detector_a_phone_is_simply_not_judged(make_pipeline: Factory) -> None:
    pipeline, events, _ = make_pipeline()
    run(pipeline, stream([Activity(Act.PHONE, 60.0, 8.0, amplitude=14.0)], 100.0))
    assert not pipeline.phone_detection
    assert all(event.kind != EventKind.PHONE_USE for event in events)


def test_new_thresholds_mid_closure_keep_the_closure_in_progress(make_pipeline: Factory) -> None:
    pipeline, events, _ = make_pipeline()
    sleep = Activity(Act.MICROSLEEP, 60.0, 1.5, amplitude=4.0)
    changed = EdgeConfig(version=4, site=DEMO_SITE, fatigue=FatigueThresholds(perclos_caution=0.2))
    for frame in stream([sleep], 75.0).frames():
        if abs(frame.t - (sleep.closure_onset + 0.2)) < 0.5 / FPS:
            pipeline.apply_config(changed)
        pipeline.on_frame(frame)
    opened = [event for event in events if event.type == EventType.EPISODE_OPENED]
    assert [event.kind for event in opened] == [EventKind.MICROSLEEP]
    assert (opened[0].occurred_at - pipeline._events.wall(sleep.closure_onset)).total_seconds() <= 0.65
    assert opened[0].config_version == 4


def test_a_shorter_episode_cooldown_from_central_applies_to_the_next_episode(make_pipeline: Factory) -> None:
    pipeline, events, _ = make_pipeline()
    pipeline.apply_config(EdgeConfig(version=5, site=DEMO_SITE, alarm=AlarmTiming(episode_cooldown_s=0.0)))
    injected = [Activity(Act.MICROSLEEP, start, 1.0, amplitude=4.0) for start in (50.0, 90.0)]
    run(pipeline, stream(injected, 130.0))
    opened = [event for event in events if event.type == EventType.EPISODE_OPENED]
    assert len(opened) == 2 and opened[0].episode_id != opened[1].episode_id
