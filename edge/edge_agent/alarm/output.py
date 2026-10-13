"""Local alarm outputs in the cab. The alarm never waits for the network or the control room.

* ``terminal`` writes a bell and a status line to a stream, for the bench and the demo
* ``beep`` sounds the Windows speaker through ``winsound`` from a worker thread, repeating while in ALARM
* ``gpio`` is a stub with the shape of a buzzer and a beacon on output pins; it records writes so tests can assert
  on them, and a cab computer would replace it with its GPIO library
"""

from __future__ import annotations

import logging
import sys
import threading
from collections.abc import Callable
from dataclasses import dataclass, field
from enum import StrEnum
from typing import Protocol, TextIO

from guard_contracts.enums import AlarmLevel

log = logging.getLogger(__name__)

ALARM_TONE_HZ = (2400, 1800)
CAUTION_TONE_HZ = 1200
TONE_MS = 250
BUZZER_PIN = 17
BEACON_PIN = 27
BELL = "\a"


class OutputKind(StrEnum):
    TERMINAL = "terminal"
    BEEP = "beep"
    GPIO = "gpio"
    NONE = "none"


class AlarmOutput(Protocol):
    def set_level(self, level: AlarmLevel) -> None: ...

    def close(self) -> None: ...


class NullOutput:
    def set_level(self, level: AlarmLevel) -> None:
        return None

    def close(self) -> None:
        return None


class TerminalOutput:
    def __init__(self, stream: TextIO | None = None) -> None:
        self._stream = stream if stream is not None else sys.stderr
        self._level = AlarmLevel.NORMAL

    def set_level(self, level: AlarmLevel) -> None:
        if level == self._level:
            return
        self._level = level
        bell = BELL if level == AlarmLevel.ALARM else ""
        self._stream.write(f"{bell}[cab alarm] {level.name}\n")
        self._stream.flush()

    def close(self) -> None:
        self.set_level(AlarmLevel.NORMAL)


@dataclass
class GpioStubOutput:
    writes: list[tuple[int, bool]] = field(default_factory=list)
    level: AlarmLevel = AlarmLevel.NORMAL

    def set_level(self, level: AlarmLevel) -> None:
        if level == self.level:
            return
        self.level = level
        self.writes.append((BUZZER_PIN, level == AlarmLevel.ALARM))
        self.writes.append((BEACON_PIN, level >= AlarmLevel.CAUTION))

    def close(self) -> None:
        self.set_level(AlarmLevel.NORMAL)


class BeepOutput:
    """Repeats a two-tone alarm while in ALARM and gives one chime on entering CAUTION (Windows speaker by default).

    The tones play on a worker thread, so a 250 ms beep never delays the frame loop. ``beep`` is injectable so the
    behaviour is tested without a speaker.
    """

    def __init__(self, beep: Callable[[int, int], None] | None = None) -> None:
        if beep is None:
            import winsound

            beep = winsound.Beep
        self._beep = beep
        self._level = AlarmLevel.NORMAL
        self._chimed = False
        self._wake = threading.Event()
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._run, name="cab-alarm", daemon=True)
        self._thread.start()

    def set_level(self, level: AlarmLevel) -> None:
        if level == self._level:
            return
        self._level = level
        self._chimed = False
        self._wake.set()

    def _sound(self) -> None:
        if self._level == AlarmLevel.ALARM:
            for tone in ALARM_TONE_HZ:
                self._beep(tone, TONE_MS)
            self._wake.set()
        elif self._level == AlarmLevel.CAUTION and not self._chimed:
            self._chimed = True
            self._beep(CAUTION_TONE_HZ, TONE_MS)

    def _run(self) -> None:
        while not self._stop.is_set():
            self._wake.wait(timeout=0.5)
            self._wake.clear()
            if self._stop.is_set():
                return
            try:
                self._sound()
            except RuntimeError:
                log.warning("cab speaker unavailable", exc_info=True)
                self._stop.wait(5.0)

    def close(self) -> None:
        self._stop.set()
        self._wake.set()
        self._thread.join(timeout=2.0)


def make_output(kind: OutputKind) -> AlarmOutput:
    if kind == OutputKind.BEEP:
        return BeepOutput()
    if kind == OutputKind.GPIO:
        return GpioStubOutput()
    if kind == OutputKind.TERMINAL:
        return TerminalOutput()
    return NullOutput()
