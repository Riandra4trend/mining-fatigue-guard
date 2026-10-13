"""Eyes off road, nodding off and yawning, relative to the calibrated forward pose."""

from __future__ import annotations

from edge_agent.fatigue.head import HeadPoseMonitor, HeadState
from edge_agent.fatigue.yawn import YawnDetector
from guard_contracts.config import FatigueThresholds

FPS = 15.0


def head_run(
    monitor: HeadPoseMonitor, poses: list[tuple[float, float]], closing: bool, moving: bool = True, start: float = 0.0
) -> list[HeadState]:
    return [
        monitor.update(start + index / FPS, pitch, yaw, eyes_closing=closing, moving=moving)
        for index, (pitch, yaw) in enumerate(poses)
    ]


def test_a_mirror_check_glance_is_not_eyes_off_road() -> None:
    states = head_run(HeadPoseMonitor(FatigueThresholds()), [(0, 0)] * 5 + [(0, 45)] * 18 + [(0, 0)] * 5, False)
    assert not any(state.eyes_off_road for state in states)


def test_looking_away_for_two_seconds_while_moving_is_eyes_off_road() -> None:
    states = head_run(HeadPoseMonitor(FatigueThresholds()), [(0, 0)] * 5 + [(0, 45)] * 40, False)
    first = next(index for index, state in enumerate(states) if state.eyes_off_road)
    assert (first - 5) / FPS >= 2.0


def test_looking_down_at_the_dashboard_counts_too_but_not_while_parked() -> None:
    poses = [(0, 0)] * 5 + [(-30, 0)] * 40
    assert any(state.eyes_off_road for state in head_run(HeadPoseMonitor(FatigueThresholds()), poses, False))
    parked = head_run(HeadPoseMonitor(FatigueThresholds()), poses, False, moving=False)
    assert not any(state.eyes_off_road for state in parked)


def test_jitter_at_the_boundary_does_not_restart_the_off_road_clock() -> None:
    poses = [(0, 0)] * 3 + [(0, 32), (0, 28)] * 20
    states = head_run(HeadPoseMonitor(FatigueThresholds()), poses, False)
    assert states[-1].eyes_off_road


def test_a_fast_head_drop_with_closing_eyes_is_a_nod() -> None:
    poses = [(0, 0)] * 10 + [(-4.0 * step, 0) for step in range(1, 6)] + [(-20, 0)] * 5
    assert any(state.nod for state in head_run(HeadPoseMonitor(FatigueThresholds()), poses, closing=True))


def test_the_same_drop_with_open_eyes_is_a_look_down_not_a_nod() -> None:
    poses = [(0, 0)] * 10 + [(-4.0 * step, 0) for step in range(1, 6)] + [(-20, 0)] * 5
    assert not any(state.nod for state in head_run(HeadPoseMonitor(FatigueThresholds()), poses, closing=False))


def test_a_slow_slump_is_not_a_nod() -> None:
    poses = [(0, 0)] * 5 + [(-0.6 * step, 0) for step in range(1, 40)]
    assert not any(state.nod for state in head_run(HeadPoseMonitor(FatigueThresholds()), poses, closing=True))


def test_a_yawn_is_counted_once_and_talking_is_not_a_yawn() -> None:
    detector = YawnDetector(FatigueThresholds(yawn_min_s=1.5))
    confirmed = [detector.update(index / FPS, 0.9, 0.04) for index in range(int(4 * FPS))]
    assert sum(confirmed) == 1
    talk = YawnDetector(FatigueThresholds())
    talking = [talk.update(index / FPS, 0.25 if index % 4 else 0.45, 0.04) for index in range(int(10 * FPS))]
    assert not any(talking)


def test_several_yawns_in_the_window_are_frequent_yawning() -> None:
    detector = YawnDetector(FatigueThresholds(yawn_caution_count=3, yawn_window_s=600))
    t = 0.0
    for _ in range(3):
        for _ in range(int(3 * FPS)):
            detector.update(t, 0.9, 0.04)
            t += 1 / FPS
        for _ in range(int(60 * FPS)):
            detector.update(t, 0.04, 0.04)
            t += 1 / FPS
    assert detector.frequent(t)
    assert not detector.frequent(t + 700)
