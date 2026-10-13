"""Runs the zone tracker and the driving rules on every telemetry sample and groups rule changes into episodes."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from guard_contracts.config import ComplianceThresholds
from guard_contracts.enums import EventKind
from guard_contracts.geometry import Point, to_local
from guard_contracts.site import SiteLayout

from ..alarm.episodes import EpisodeEvent, EpisodeTracker
from .rules import HarshMotionRule, MotionRecord, NoStopRule, OverspeedRule, TelemetrySample
from .zones import ZoneState, ZoneTracker


@dataclass(frozen=True, slots=True)
class ComplianceResult:
    point: Point
    zones: ZoneState
    episodes: list[tuple[EpisodeEvent, dict[str, float]]]
    records: list[MotionRecord]


class ComplianceEngine:
    def __init__(self, site: SiteLayout, thresholds: ComplianceThresholds, new_id: Callable[[], str]) -> None:
        self._site = site
        self._zones = ZoneTracker(site, thresholds)
        self._overspeed = OverspeedRule(thresholds)
        self._no_stop = NoStopRule(thresholds)
        self._harsh = HarshMotionRule(thresholds)
        self._episodes = {
            EventKind.OVERSPEED: EpisodeTracker(thresholds.episode_cooldown_s, new_id),
            EventKind.NO_STOP_ZONE_STOP: EpisodeTracker(thresholds.episode_cooldown_s, new_id),
        }

    def reconfigure(self, site: SiteLayout, thresholds: ComplianceThresholds) -> None:
        self._site = site
        self._zones.reconfigure(site, thresholds)
        self._overspeed.t = self._no_stop.t = self._harsh.t = thresholds
        for tracker in self._episodes.values():
            tracker.set_cooldown(thresholds.episode_cooldown_s)

    def update(self, sample: TelemetrySample) -> ComplianceResult:
        point = to_local(sample.lat, sample.lon, self._site.origin_lat, self._site.origin_lon)
        zones = self._zones.update(point, sample.accuracy_m, sample.heading_deg)
        episodes: list[tuple[EpisodeEvent, dict[str, float]]] = []
        for change in (self._overspeed.update(sample, zones), self._no_stop.update(sample, zones)):
            if change is None:
                continue
            tracker = self._episodes[change.kind]
            event = (
                tracker.activate(sample.t, [change.kind], retrigger=True) if change.active else tracker.clear(sample.t)
            )
            if event is not None:
                episodes.append((event, change.metrics))
        record = self._harsh.update(sample, zones)
        return ComplianceResult(point, zones, episodes, [] if record is None else [record])
