"""Blinks, microsleeps and PERCLOS on hand-made closure sequences, mostly at 15 fps.

Closures are timed where they cross their thresholds, interpolated between frames, so a jump from 0.0 to 0.9 between
two frames starts the closure eight ninths of the way between them.
"""

from __future__ import annotations

import pytest

from edge_agent.fatigue.closure import BlinkStats, ClosureEpisode, ClosureUpdate, EyeClosureTracker
from edge_agent.fatigue.perclos import PerclosWindow
from guard_contracts.config import FatigueThresholds

FPS = 15.0
RAMP_S = 0.1


def run(tracker: EyeClosureTracker, closures: list[float | None]) -> list[ClosureUpdate]:
    return [tracker.update(index / FPS, closure) for index, closure in enumerate(closures)]


def test_a_normal_blink_is_one_short_episode_and_never_a_microsleep() -> None:
    updates = run(EyeClosureTracker(FatigueThresholds()), [0.0] * 5 + [0.9, 1.0] + [0.0] * 5)
    finished = [u.finished for u in updates if u.finished is not None]
    assert len(finished) == 1
    assert finished[0].duration == pytest.approx((6.4 - (4 + 0.8 / 0.9)) / FPS)
    assert not any(u.microsleep for u in updates)


def test_microsleep_is_raised_while_the_eyes_are_still_closed() -> None:
    updates = run(EyeClosureTracker(FatigueThresholds()), [0.0] * 3 + [1.0] * 30)
    first = next(index for index, u in enumerate(updates) if u.microsleep)
    assert first == 3 + 8
    assert updates[first].closed
    assert updates[first].closed_for == pytest.approx(8.2 / FPS)


def test_one_noisy_open_frame_does_not_split_a_long_closure() -> None:
    updates = run(EyeClosureTracker(FatigueThresholds()), [1.0] * 6 + [0.3] + [1.0] * 6 + [0.0, 0.0])
    finished = [u.finished for u in updates if u.finished is not None]
    assert len(finished) == 1
    assert finished[0].duration == pytest.approx(12.4 / FPS)
    assert finished[0].microsleep


def trapezoid(t: float, closed_s: float) -> float:
    """One closure from 1 s: closing over RAMP_S, held, reopening over RAMP_S, past 80 percent on the way in and
    60 percent on the way out for exactly ``closed_s``."""
    rise_end = 1.0 + RAMP_S
    fall_start = rise_end + closed_s - 0.6 * RAMP_S
    if t < 1.0 or t > fall_start + RAMP_S:
        return 0.0
    if t < rise_end:
        return (t - 1.0) / RAMP_S
    return 1.0 if t <= fall_start else 1.0 - (t - fall_start) / RAMP_S


def closure_updates(fps: float, offset: float, closed_s: float) -> list[ClosureUpdate]:
    tracker = EyeClosureTracker(FatigueThresholds())
    times = [offset + index / fps for index in range(int(3 * fps))]
    return [tracker.update(t, trapezoid(t, closed_s)) for t in times]


@pytest.mark.parametrize("fps", [10.0, 15.0, 30.0])
def test_closure_timing_and_the_microsleep_decision_do_not_depend_on_the_frame_rate(fps: float) -> None:
    for phase in range(5):
        offset = phase / (5 * fps)
        slow_blink = closure_updates(fps, offset, closed_s=0.44)
        microsleep = closure_updates(fps, offset, closed_s=0.56)
        assert not any(update.microsleep for update in slow_blink)
        assert any(update.microsleep for update in microsleep)
        (episode,) = [update.finished for update in slow_blink if update.finished is not None]
        assert episode.duration == pytest.approx(0.44, abs=0.5 / fps)


def test_partial_reopening_inside_the_hysteresis_band_keeps_the_eyes_closed() -> None:
    updates = run(EyeClosureTracker(FatigueThresholds()), [1.0] * 3 + [0.7] * 6)
    assert all(u.closed for u in updates)


def test_losing_the_face_for_more_than_a_second_ends_a_closure_without_counting_it() -> None:
    updates = run(EyeClosureTracker(FatigueThresholds()), [1.0] * 3 + [None] * 20)
    assert not updates[-1].closed
    assert all(u.finished is None for u in updates)


def test_slow_blinks_are_counted_in_their_window_and_microsleeps_are_not() -> None:
    stats = BlinkStats(FatigueThresholds(slow_blink_window_s=60))
    stats.add(ClosureEpisode(start=1.0, duration=0.1, microsleep=False))
    stats.add(ClosureEpisode(start=2.0, duration=0.35, microsleep=False))
    stats.add(ClosureEpisode(start=3.0, duration=1.2, microsleep=True))
    assert stats.slow_blinks(10.0) == 1
    assert stats.blinks_per_minute(10.0) == pytest.approx(2.0)
    assert stats.slow_blinks(70.0) == 0


def test_perclos_is_the_time_weighted_closed_share_of_the_window() -> None:
    window = PerclosWindow(window_s=60.0, min_coverage=0.5)
    for index in range(int(60 * FPS) + 1):
        t = index / FPS
        window.add(t, (t % 10.0) < 2.0)
    assert window.value() == pytest.approx(0.2, abs=0.01)


def test_perclos_is_withheld_until_the_window_has_enough_valid_time() -> None:
    window = PerclosWindow(window_s=60.0, min_coverage=0.5)
    for index in range(int(20 * FPS)):
        window.add(index / FPS, False)
    assert window.value() is None


def test_dropped_frames_and_frames_without_a_face_do_not_bias_perclos() -> None:
    steady, uneven, gaps = PerclosWindow(60.0, 0.5), PerclosWindow(60.0, 0.5), PerclosWindow(60.0, 0.2)
    for index in range(int(60 * FPS) + 1):
        t = index / FPS
        closed = (t % 6.0) < 1.5
        steady.add(t, closed)
        if index % 3 != 0:
            uneven.add(t, closed)
        gaps.add(t, None if 10.0 < t < 30.0 else closed)
    assert steady.value() == pytest.approx(0.25, abs=0.02)
    assert uneven.value() == pytest.approx(0.25, abs=0.03)
    assert gaps.value() == pytest.approx(0.25, abs=0.03)
    assert gaps.valid_seconds() == pytest.approx(40.0, abs=0.5)


def test_old_samples_leave_the_window() -> None:
    window = PerclosWindow(window_s=60.0, min_coverage=0.5)
    for index in range(int(120 * FPS) + 1):
        t = index / FPS
        window.add(t, t < 60.0)
    assert window.value() == pytest.approx(0.0, abs=0.01)


def test_confirming_that_the_eyes_reopened_does_not_stretch_the_closure() -> None:
    tracker = EyeClosureTracker(FatigueThresholds(microsleep_s=0.5, reopen_frames=2))
    updates = run(tracker, [1.0] * 7 + [0.0, 0.0])
    assert not any(update.microsleep for update in updates)
    finished = [update.finished for update in updates if update.finished is not None]
    assert finished[0].duration == pytest.approx(6.4 / FPS)
