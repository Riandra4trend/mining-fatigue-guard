"""Shifts in site time (WIB, UTC+7, no daylight saving): day 06:00 to 18:00, night 18:00 to 06:00."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, time, timedelta, timezone

from guard_contracts.enums import ShiftName

WIB = timezone(timedelta(hours=7), "WIB")
SITE_TIMEZONE = "Asia/Jakarta"
DAY_START = time(6, 0)
NIGHT_START = time(18, 0)
SHIFT_HOURS = 12


@dataclass(frozen=True, slots=True)
class ShiftWindow:
    name: ShiftName
    day: date
    start: datetime
    end: datetime

    def hour_of(self, moment: datetime) -> int:
        """1 for the first hour of the shift, 12 for the last."""
        return min(SHIFT_HOURS, max(1, int((moment - self.start).total_seconds() // 3600) + 1))

    def contains(self, moment: datetime) -> bool:
        return self.start <= moment < self.end


def shift_window(name: ShiftName, day: date) -> ShiftWindow:
    start_time = DAY_START if name == ShiftName.DAY else NIGHT_START
    start = datetime.combine(day, start_time, tzinfo=WIB)
    return ShiftWindow(name, day, start, start + timedelta(hours=SHIFT_HOURS))


def shift_at(moment: datetime) -> ShiftWindow:
    local = moment.astimezone(WIB)
    if DAY_START <= local.time() < NIGHT_START:
        return shift_window(ShiftName.DAY, local.date())
    day = local.date() if local.time() >= NIGHT_START else local.date() - timedelta(days=1)
    return shift_window(ShiftName.NIGHT, day)
