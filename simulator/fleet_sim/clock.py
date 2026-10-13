"""The simulation clock: seconds since the run started, mapped onto a wall-clock origin.

In the demo the central API reads this same clock, so a backfilled shift is stored with the times it happened and
nothing arrives "late" except what a coverage gap really delayed. Once the backfill has caught up with real time,
the fleet is paced by the real clock.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta


class SimClock:
    def __init__(self, origin: datetime) -> None:
        self.origin = origin
        self.t = 0.0

    def now(self) -> datetime:
        return self.origin + timedelta(seconds=self.t)

    def epoch(self) -> float:
        return self.now().timestamp()

    def behind_real_time_s(self) -> float:
        return (datetime.now(UTC) - self.now()).total_seconds()
