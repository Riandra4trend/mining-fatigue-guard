"""Steps every simulated cab together, delivers their outboxes and heartbeats, and paces to real time when live."""

from __future__ import annotations

import threading
import time
from collections.abc import Callable
from dataclasses import dataclass

from .clock import SimClock
from .truck import SimTruck


@dataclass(frozen=True, slots=True)
class Cadence:
    step_s: float = 1.0
    deliver_s: float = 2.0
    heartbeat_s: float | None = 10.0


class Fleet:
    def __init__(self, trucks: list[SimTruck], clock: SimClock, on_tick: Callable[[], None] | None = None) -> None:
        self.trucks = trucks
        self.clock = clock
        self._on_tick = on_tick
        self._next_delivery = 0.0
        self._next_heartbeat = 0.0

    def step(self, cadence: Cadence) -> None:
        target = self.clock.t + cadence.step_s
        for truck in self.trucks:
            truck.advance(target)
        self.clock.t = target
        if target >= self._next_delivery:
            for truck in self.trucks:
                truck.deliver()
            self._next_delivery = target + cadence.deliver_s
        if cadence.heartbeat_s is not None and target >= self._next_heartbeat:
            for truck in self.trucks:
                truck.send_heartbeat()
            self._next_heartbeat = target + cadence.heartbeat_s
        if self._on_tick is not None:
            self._on_tick()

    def run_fast(self, until_t: float, cadence: Cadence) -> None:
        while self.clock.t < until_t:
            self.step(cadence)

    def catch_up(self, cadence: Cadence) -> None:
        """Runs flat out until the simulation clock has reached the real clock."""
        while self.clock.behind_real_time_s() > cadence.step_s:
            self.step(cadence)

    def run_paced(self, duration_s: float, cadence: Cadence, stop: threading.Event) -> None:
        end = self.clock.t + duration_s
        while self.clock.t < end and not stop.is_set():
            self.step(cadence)
            ahead = -self.clock.behind_real_time_s()
            if ahead > 0:
                stop.wait(min(ahead, cadence.step_s))

    def close(self) -> None:
        for truck in self.trucks:
            truck.close()


def wait_until(predicate: Callable[[], bool], timeout_s: float) -> bool:
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        if predicate():
            return True
        time.sleep(0.05)
    return predicate()
