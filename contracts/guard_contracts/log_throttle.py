"""Lets a repeating log line out once per key and interval and counts the rest.

For failures inside loops (a delivery retry, a frame, a reconnect): the first one is logged with its cause, later
ones only as a count, so a pit-wide network outage does not fill the cab computer's disk with identical lines.
"""

from __future__ import annotations

import logging
import time
from collections.abc import Callable
from typing import Any


class ThrottledLogger:
    def __init__(
        self, logger: logging.Logger, interval_s: float = 60.0, clock: Callable[[], float] = time.monotonic
    ) -> None:
        self._log = logger
        self._interval = interval_s
        self._clock = clock
        self._last: dict[str, float] = {}
        self._suppressed: dict[str, int] = {}

    def log(self, level: int, key: str, msg: str, exc_info: bool = False, **fields: Any) -> bool:
        """Logs unless ``key`` was logged within the interval; ``exc_info`` attaches the exception being handled."""
        now = self._clock()
        last = self._last.get(key)
        if last is not None and now - last < self._interval:
            self._suppressed[key] = self._suppressed.get(key, 0) + 1
            return False
        self._last[key] = now
        suppressed = self._suppressed.pop(key, 0)
        extra = {**fields, "suppressed": suppressed} if suppressed else fields
        self._log.log(level, msg, exc_info=exc_info, extra=extra)
        return True

    def reset(self, key: str) -> None:
        self._last.pop(key, None)
        self._suppressed.pop(key, None)
