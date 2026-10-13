"""Cab alarm outputs: a caution chimes once, an alarm keeps sounding until it clears, and the terminal output."""

from __future__ import annotations

import io
import time
from collections.abc import Callable

from edge_agent.alarm.output import ALARM_TONE_HZ, CAUTION_TONE_HZ, BeepOutput, TerminalOutput
from guard_contracts.enums import AlarmLevel


def wait_until(predicate: Callable[[], bool], timeout_s: float = 5.0) -> bool:
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        if predicate():
            return True
        time.sleep(0.01)
    return predicate()


def test_a_caution_chimes_once_and_an_alarm_repeats_until_it_clears() -> None:
    tones: list[int] = []

    def speaker(hz: int, _ms: int) -> None:
        tones.append(hz)
        time.sleep(0.02)

    output = BeepOutput(beep=speaker)
    try:
        output.set_level(AlarmLevel.CAUTION)
        assert wait_until(lambda: len(tones) == 1)
        time.sleep(1.2)
        assert tones == [CAUTION_TONE_HZ]
        output.set_level(AlarmLevel.ALARM)
        assert wait_until(lambda: tones.count(ALARM_TONE_HZ[0]) >= 3)
        output.set_level(AlarmLevel.NORMAL)
        time.sleep(0.1)
        settled = len(tones)
        time.sleep(0.8)
        assert len(tones) == settled
    finally:
        output.close()


def test_the_terminal_output_rings_the_bell_only_for_an_alarm() -> None:
    stream = io.StringIO()
    output = TerminalOutput(stream)
    for level in (AlarmLevel.CAUTION, AlarmLevel.CAUTION, AlarmLevel.ALARM, AlarmLevel.NORMAL):
        output.set_level(level)
    lines = stream.getvalue().splitlines()
    assert lines == ["[cab alarm] CAUTION", "\a[cab alarm] ALARM", "[cab alarm] NORMAL"]
