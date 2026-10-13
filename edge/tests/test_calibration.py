"""Per-operator baseline: measured at shift start, robust to blinks and glances, checked against the stored one."""

from __future__ import annotations

import numpy as np
import pytest

from edge_agent.fatigue.calibration import (
    CalibrationError,
    Calibrator,
    OperatorBaseline,
    eye_drop,
    population_baseline,
)
from edge_agent.landmarks.behaviour import Behaviour, BehaviourProfile
from edge_agent.landmarks.face_model import Camera, FaceShape
from edge_agent.landmarks.schedule import schedule
from edge_agent.landmarks.synthetic import OperatorFace, SyntheticFrameSource
from edge_agent.signals.extractor import FaceSignals, SignalExtractor
from guard_contracts.config import FatigueThresholds


def calibrate(face: OperatorFace, seconds: float = 30.0, seed: int = 1) -> OperatorBaseline:
    profile = BehaviourProfile(blink_rate_per_min=18, glance_rate_per_min=3)
    behaviour = Behaviour(schedule(profile, seconds + 1, np.random.default_rng(seed), []), profile, seed)
    source = SyntheticFrameSource(behaviour, face, 15.0, seconds + 0.1, seed)
    calibrator = Calibrator("OP-001", FatigueThresholds(calibration_s=seconds), 0.0)
    extractor = SignalExtractor()
    for frame in source.frames():
        calibrator.add(extractor.extract(frame.t, frame.synthetic))
    assert calibrator.due(seconds)
    return calibrator.result()


def test_baseline_matches_the_operators_own_eyes_not_a_population_value() -> None:
    narrow = calibrate(OperatorFace(shape=FaceShape(eye_open_gap_mm=6.6)))
    wide = calibrate(OperatorFace(shape=FaceShape(eye_open_gap_mm=10.2)))
    assert narrow.open_ear == pytest.approx(0.22, abs=0.02)
    assert wide.open_ear == pytest.approx(0.34, abs=0.02)
    assert narrow.closed_ear < 0.6 * narrow.open_ear


def test_forward_pose_absorbs_the_camera_mounting_angle() -> None:
    baseline = calibrate(OperatorFace(pitch_offset=-8.0, yaw_offset=12.0))
    assert baseline.pitch0 == pytest.approx(-8.0, abs=3.0)
    assert baseline.yaw0 == pytest.approx(12.0, abs=3.0)


def test_closure_is_zero_for_the_operators_open_eyes_and_one_when_closed() -> None:
    baseline = calibrate(OperatorFace())
    assert baseline.closure(baseline.open_ear) == 0.0
    assert baseline.closure(baseline.closed_ear) == 1.0
    assert 0.4 < baseline.closure((baseline.open_ear + baseline.closed_ear) / 2) < 0.6


def test_calibration_fails_when_the_face_is_mostly_missing() -> None:
    calibrator = Calibrator("OP-001", FatigueThresholds(calibration_s=10), 0.0)
    for index in range(150):
        calibrator.add(FaceSignals(t=index / 15, face=index % 3 == 0, ear=0.3, mar=0.03, pitch=0.0, yaw=0.0))
    with pytest.raises(CalibrationError) as error:
        calibrator.result()
    assert error.value.reason == "face_not_visible"


def test_calibration_refuses_an_implausible_eye_ratio() -> None:
    calibrator = Calibrator("OP-001", FatigueThresholds(calibration_s=10), 0.0)
    for index in range(150):
        calibrator.add(FaceSignals(t=index / 15, face=True, ear=0.9, mar=0.03, pitch=0.0, yaw=0.0))
    with pytest.raises(CalibrationError, match="implausible_eye_ratio"):
        calibrator.result()


def test_only_less_open_eyes_than_usual_count_as_suspicious_drift() -> None:
    stored = calibrate(OperatorFace())
    drowsy = calibrate(OperatorFace(shape=FaceShape(eye_open_gap_mm=6.0)))
    alert_wide = calibrate(OperatorFace(shape=FaceShape(eye_open_gap_mm=11.0)))
    assert eye_drop(drowsy, stored) > 0.25
    assert eye_drop(alert_wide, stored) < 0


def test_population_baseline_is_marked_so_head_rules_wait_for_a_real_one() -> None:
    baseline = population_baseline("OP-009")
    assert baseline.population_default
    assert baseline.closure(0.08) == 1.0


def test_calibration_ignores_the_camera_distance() -> None:
    near = calibrate(OperatorFace(camera=Camera(distance_mm=400)))
    far = calibrate(OperatorFace(camera=Camera(distance_mm=800)))
    assert near.open_ear == pytest.approx(far.open_ear, abs=0.01)
