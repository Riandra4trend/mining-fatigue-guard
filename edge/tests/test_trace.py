"""The signal trace attached to fatigue events."""

from __future__ import annotations

import pytest

from edge_agent.trace import TraceBuffer


def test_samples_sit_on_a_fixed_five_hertz_grid_with_their_own_offsets() -> None:
    buffer = TraceBuffer()
    for index in range(15 * 20):
        buffer.add(index / 15, 0.1, -2.0, 1.0)
    trace = buffer.snapshot(299 / 15)
    assert trace is not None
    assert len(trace.offsets_s) == len(trace.closure) == 60
    steps = {round(b - a, 3) for a, b in zip(trace.offsets_s, trace.offsets_s[1:], strict=False)}
    assert steps == {0.2}
    assert trace.offsets_s[-1] <= 0 and trace.start_offset_s == trace.offsets_s[0]


def test_a_camera_gap_shows_as_a_gap_in_the_offsets() -> None:
    buffer = TraceBuffer()
    for t in [0.0, 0.2, 0.4, 2.4, 2.6]:
        buffer.add(t, 0.0, 0.0, 0.0)
    trace = buffer.snapshot(2.6)
    assert trace is not None
    assert trace.offsets_s == pytest.approx([-2.6, -2.4, -2.2, -0.2, 0.0])
