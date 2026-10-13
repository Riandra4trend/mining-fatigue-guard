"""Per-shift fatigue report: alerts per hour of shift and per operator, plus alarm-management health.

Hour of shift (1 to 12) rather than clock time, because fatigue tracks time on duty and the circadian low, and a
night shift crosses midnight. The alarm-management figures follow ANSI/ISA-18.2: time to acknowledge, floods
(10 or more alarms in 10 minutes for one console) and how often alarms were shelved.
"""

from __future__ import annotations

import statistics
from collections import Counter
from datetime import date, datetime, timedelta

from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from guard_contracts.enums import EventKind, EventType, Severity, ShiftName

from ..models import Acknowledgement, Alert, EventRow, Shelf
from ..shifts import SHIFT_HOURS, SITE_TIMEZONE, ShiftWindow, shift_window

FLOOD_WINDOW = timedelta(minutes=10)
FLOOD_COUNT = 10
FAST_ACK_S = 60.0
FATIGUE_CAUTIONS = {EventKind.PERCLOS_HIGH.value, EventKind.SLOW_BLINKS.value, EventKind.FREQUENT_YAWNING.value}


class HourBucket(BaseModel):
    hour: int
    starts_at: datetime
    critical: int = 0
    warning: int = 0
    info: int = 0


class OperatorRow(BaseModel):
    operator_id: str
    operator_name: str | None
    trucks: list[str]
    alerts: int
    critical: int
    microsleeps: int
    eyes_off_road: int
    phone_use: int
    fatigue_cautions: int
    overspeed: int
    harsh_events: int
    peak_hour: int | None


class AckStats(BaseModel):
    acknowledged: int
    awaiting: int
    median_s: float | None
    p90_s: float | None
    within_60s_share: float | None
    by_action: dict[str, int]


class ShiftReport(BaseModel):
    shift: ShiftName
    day: date
    start: datetime
    end: datetime
    timezone: str
    current_hour: int | None
    alerts: int
    critical: int
    warning: int
    records: int
    by_hour: list[HourBucket]
    by_kind: dict[str, int]
    operators: list[OperatorRow]
    acknowledgements: AckStats
    peak_alerts_10min: int
    flood_windows: int
    shelves: int


def _floods(times: list[datetime]) -> tuple[int, int]:
    ordered, peak, floods, start = sorted(times), 0, 0, 0
    flood_until: datetime | None = None
    for end, moment in enumerate(ordered):
        while moment - ordered[start] >= FLOOD_WINDOW:
            start += 1
        count = end - start + 1
        peak = max(peak, count)
        if count >= FLOOD_COUNT and (flood_until is None or moment >= flood_until):
            floods += 1
            flood_until = moment + FLOOD_WINDOW
    return peak, floods


def _ack_stats(session: Session, alerts: list[Alert]) -> AckStats:
    ackable = [alert for alert in alerts if alert.requires_ack]
    ids = [alert.id for alert in ackable]
    first_ack: dict[int, datetime] = dict(
        session.execute(
            select(Acknowledgement.alert_id, func.min(Acknowledgement.at))
            .where(Acknowledgement.alert_id.in_(ids))
            .group_by(Acknowledgement.alert_id)
        ).all()
    )
    actions = Counter(session.scalars(select(Acknowledgement.action).where(Acknowledgement.alert_id.in_(ids))))
    delays = sorted((first_ack[a.id] - a.opened_at).total_seconds() for a in ackable if a.id in first_ack)
    return AckStats(
        acknowledged=len(delays),
        awaiting=sum(1 for alert in ackable if alert.acknowledged_at is None),
        median_s=round(statistics.median(delays), 1) if delays else None,
        p90_s=round(statistics.quantiles(delays, n=10)[-1], 1) if len(delays) >= 2 else None,
        within_60s_share=round(sum(1 for d in delays if d <= FAST_ACK_S) / len(delays), 3) if delays else None,
        by_action=dict(actions),
    )


def _operators(
    window: ShiftWindow, alerts: list[Alert], records: list[EventRow], names: dict[str, str]
) -> list[OperatorRow]:
    rows: list[OperatorRow] = []
    for operator_id in sorted(
        {a.operator_id for a in alerts if a.operator_id} | {r.operator_id for r in records if r.operator_id}
    ):
        own = [alert for alert in alerts if alert.operator_id == operator_id]
        own_records = [record for record in records if record.operator_id == operator_id]
        hours = Counter(window.hour_of(alert.opened_at) for alert in own if alert.requires_ack)
        rows.append(
            OperatorRow(
                operator_id=operator_id,
                operator_name=names.get(operator_id),
                trucks=sorted({a.truck_id for a in own} | {r.truck_id for r in own_records}),
                alerts=len(own),
                critical=sum(1 for a in own if a.severity == Severity.CRITICAL),
                microsleeps=sum(a.occurrences for a in own if EventKind.MICROSLEEP.value in a.causes),
                eyes_off_road=sum(1 for a in own if EventKind.EYES_OFF_ROAD.value in a.causes),
                phone_use=sum(1 for a in own if EventKind.PHONE_USE.value in a.causes),
                fatigue_cautions=sum(1 for a in own if FATIGUE_CAUTIONS & set(a.causes)),
                overspeed=sum(a.occurrences for a in own if a.kind == EventKind.OVERSPEED),
                harsh_events=sum(
                    1 for r in own_records if r.kind in {EventKind.HARSH_BRAKING, EventKind.HARSH_ACCELERATION}
                ),
                peak_hour=hours.most_common(1)[0][0] if hours else None,
            )
        )
    return sorted(rows, key=lambda row: (-row.critical, -row.alerts, row.operator_id))


def shift_report(session: Session, name: ShiftName, day: date, now: datetime, names: dict[str, str]) -> ShiftReport:
    window = shift_window(name, day)
    alerts = list(session.scalars(select(Alert).where(Alert.opened_at >= window.start, Alert.opened_at < window.end)))
    records = list(
        session.scalars(
            select(EventRow).where(
                EventRow.type == EventType.RECORD,
                EventRow.occurred_at >= window.start,
                EventRow.occurred_at < window.end,
            )
        )
    )
    buckets = [HourBucket(hour=h, starts_at=window.start + timedelta(hours=h - 1)) for h in range(1, SHIFT_HOURS + 1)]
    for alert in alerts:
        bucket = buckets[window.hour_of(alert.opened_at) - 1]
        setattr(bucket, alert.severity, getattr(bucket, alert.severity) + 1)
    for record in records:
        buckets[window.hour_of(record.occurred_at) - 1].info += 1
    peak, floods = _floods([alert.opened_at for alert in alerts if alert.requires_ack])
    shelves = session.scalar(
        select(func.count()).where(Shelf.shelved_at >= window.start, Shelf.shelved_at < window.end)
    )
    return ShiftReport(
        shift=name,
        day=day,
        start=window.start,
        end=window.end,
        timezone=SITE_TIMEZONE,
        current_hour=window.hour_of(now) if window.contains(now) else None,
        alerts=len(alerts),
        critical=sum(1 for a in alerts if a.severity == Severity.CRITICAL),
        warning=sum(1 for a in alerts if a.severity == Severity.WARNING),
        records=len(records),
        by_hour=buckets,
        by_kind=dict(Counter([a.kind for a in alerts] + [r.kind for r in records]).most_common()),
        operators=_operators(window, alerts, records, names),
        acknowledgements=_ack_stats(session, alerts),
        peak_alerts_10min=peak,
        flood_windows=floods,
        shelves=shelves or 0,
    )
