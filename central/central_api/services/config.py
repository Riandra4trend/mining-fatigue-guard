"""Versioned thresholds. Every change is a new version, so each cab heartbeat says exactly which one it runs."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from guard_contracts.config import AlarmTiming, ComplianceThresholds, EdgeConfig, FatigueThresholds, ThresholdsUpdate
from guard_contracts.enums import SnapshotPolicy
from guard_contracts.site import SiteLayout

from ..models import ConfigVersion, TruckStatus
from ..schemas import ConfigOut

SYSTEM_AUTHOR = "system"


def defaults() -> ThresholdsUpdate:
    return ThresholdsUpdate(
        fatigue=FatigueThresholds(),
        alarm=AlarmTiming(),
        compliance=ComplianceThresholds(),
        snapshot_policy=SnapshotPolicy.OFF,
    )


def current(session: Session, now: datetime) -> ConfigVersion:
    latest = session.scalar(select(ConfigVersion).order_by(ConfigVersion.version.desc()).limit(1))
    if latest is not None:
        return latest
    first = ConfigVersion(
        version=1, created_at=now, created_by=SYSTEM_AUTHOR, document=defaults().model_dump(mode="json")
    )
    session.add(first)
    session.flush()
    return first


def edge_config(row: ConfigVersion, site: SiteLayout) -> EdgeConfig:
    return EdgeConfig.model_validate({**row.document, "version": row.version, "site": site.model_dump(mode="json")})


def update(session: Session, change: ThresholdsUpdate, author: str, now: datetime) -> ConfigVersion:
    version = current(session, now).version + 1
    row = ConfigVersion(version=version, created_at=now, created_by=author, document=change.model_dump(mode="json"))
    session.add(row)
    session.flush()
    return row


def to_out(session: Session, row: ConfigVersion) -> ConfigOut:
    on_version = session.scalar(select(func.count()).where(TruckStatus.config_version == row.version)) or 0
    reporting = session.scalar(select(func.count()).select_from(TruckStatus)) or 0
    return ConfigOut(
        version=row.version,
        created_at=row.created_at,
        created_by=row.created_by,
        document=row.document,
        trucks_on_version=on_version,
        trucks_reporting=reporting,
    )
