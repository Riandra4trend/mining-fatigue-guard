"""Which zones a truck is in, with hysteresis at the boundary and a GNSS accuracy gate.

A truck counts as inside a zone as soon as it crosses the boundary, so a lower speed limit applies at the line, and
only counts as outside again once it is ``zone_buffer_m`` beyond it: a truck driving along a boundary with a few
metres of GNSS noise does not flicker between two speed limits. When the receiver reports an accuracy worse than
``max_position_accuracy_m``, typical under a high wall, membership is held as it was rather than guessed.
"""

from __future__ import annotations

from dataclasses import dataclass

from guard_contracts.config import ComplianceThresholds
from guard_contracts.geometry import Point, signed_distance
from guard_contracts.site import SiteLayout, Zone


@dataclass(frozen=True, slots=True)
class ZoneState:
    zone_ids: tuple[str, ...]
    limit_kmh: float
    limit_zone: Zone | None
    no_stop_zone: Zone | None
    grade: float
    position_trusted: bool

    @property
    def primary_zone_id(self) -> str | None:
        if self.limit_zone is not None:
            return self.limit_zone.id
        return self.zone_ids[0] if self.zone_ids else None


class ZoneTracker:
    def __init__(self, site: SiteLayout, thresholds: ComplianceThresholds) -> None:
        self._site = site
        self._t = thresholds
        self._inside: dict[str, bool] = {zone.id: False for zone in site.zones}

    def reconfigure(self, site: SiteLayout, thresholds: ComplianceThresholds) -> None:
        self._site = site
        self._t = thresholds
        self._inside = {zone.id: self._inside.get(zone.id, False) for zone in site.zones}

    def update(self, point: Point, accuracy_m: float, heading_deg: float) -> ZoneState:
        trusted = accuracy_m <= self._t.max_position_accuracy_m
        if trusted:
            for zone in self._site.zones:
                distance = signed_distance(point, zone.polygon)
                if self._inside[zone.id]:
                    self._inside[zone.id] = distance < self._t.zone_buffer_m
                else:
                    self._inside[zone.id] = distance <= 0.0
        zones = [zone for zone in self._site.zones if self._inside[zone.id]]
        limited = [zone for zone in zones if zone.speed_limit_kmh is not None]
        limit_zone = min(limited, key=lambda zone: zone.speed_limit_kmh or 0.0) if limited else None
        limit = (
            limit_zone.speed_limit_kmh
            if limit_zone is not None and limit_zone.speed_limit_kmh is not None
            else self._t.default_speed_limit_kmh
        )
        no_stop = next((zone for zone in zones if zone.no_stop), None)
        grade = sum(zone.grade_along(heading_deg) for zone in zones)
        return ZoneState(tuple(zone.id for zone in zones), limit, limit_zone, no_stop, grade, trusted)
