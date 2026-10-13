"""Haul cycles on the synthetic pit and the GNSS and IMU telemetry a truck produces driving them.

A truck loads, climbs the ramp loaded, crosses Simpang 3, dumps at the crusher or the waste dump and returns empty.
Speed follows the zone limits with a little slack, and the scenario can schedule moments when the operator speeds,
brakes hard or stops on the ramp. The IMU reads acceleration plus the grade component a real accelerometer sees, and
GNSS accuracy degrades on the pit floor, under the walls.
"""

from __future__ import annotations

import math
from collections.abc import Iterator
from dataclasses import dataclass, field

import numpy as np

from edge_agent.compliance.rules import TelemetrySample
from guard_contracts.demo_site import DEMO_SITE, ROADS
from guard_contracts.geometry import Point, point_along, point_in_polygon, polyline_length, to_latlon
from guard_contracts.site import Zone

HZ = 5.0
G = 9.81
KMH = 3.6
ACCEL_MS2, BRAKE_MS2 = 0.45, 0.9
LOOK_AHEAD_M = 45.0
CRAWL_KMH = 3.0
BAY_SPREAD_M = 22.0
BAY_SEED_OFFSET = 1
ROAD = {road.id: road.points for road in ROADS}
CYCLES = {
    "crusher": ROAD["floor-a"] + ROAD["ramp-r1"][1:] + ROAD["rim"][1:] + ROAD["crusher-road"][1:],
    "dump": ROAD["floor-b"] + ROAD["ramp-r1"][1:] + ROAD["rim"][1:] + ROAD["dump-road"][1:],
}


@dataclass(frozen=True, slots=True)
class DrivingScript:
    """Moments are armed at a time and fire at the next place they make sense (moving, or on the ramp)."""

    route: str
    start_offset_m: float = 0.0
    speeding: list[tuple[float, float]] = field(default_factory=list)
    harsh_brakes: list[float] = field(default_factory=list)
    ramp_stops: list[tuple[float, float]] = field(default_factory=list)
    load_s: float = 180.0
    dump_s: float = 75.0


def _zones_at(point: Point) -> list[Zone]:
    return [zone for zone in DEMO_SITE.zones if point_in_polygon(point, zone.polygon)]


def _limit(zones: list[Zone]) -> float:
    limits = [zone.speed_limit_kmh for zone in zones if zone.speed_limit_kmh is not None]
    return min(limits) if limits else 40.0


class TruckDrive:
    """Steps one truck through its cycles at 5 Hz; ``samples`` yields telemetry until ``end_t``."""

    def __init__(self, script: DrivingScript, seed: int) -> None:
        self._script = script
        self._rng = np.random.default_rng(seed)
        self._path = CYCLES[script.route]
        self._length = polyline_length(self._path)
        self._s = script.start_offset_m % self._length
        self._outbound = True
        self._speed = 0.0
        self._dwell_until = 0.0
        self._t = 0.0
        self._speeding = sorted(script.speeding)
        self._brakes = sorted(script.harsh_brakes)
        self._stops = sorted(script.ramp_stops)
        self._speeding_until = self._brake_until = self._stop_until = -1.0
        bay = np.random.default_rng(seed + BAY_SEED_OFFSET).uniform(-BAY_SPREAD_M, BAY_SPREAD_M, 2)
        self._bay = (float(bay[0]), float(bay[1]))

    def arm(self, speeding: list[tuple[float, float]], ramp_stops: list[tuple[float, float]]) -> None:
        """Schedules more moments while the truck drives (the demo's live part)."""
        self._speeding = sorted([*self._speeding, *speeding])
        self._stops = sorted([*self._stops, *ramp_stops])

    def _arm(self, zones: list[Zone]) -> None:
        moving_kmh = self._speed * KMH
        on_ramp = any(zone.id == "ramp-r1" for zone in zones)
        open_road = not zones or all(zone.id in ("simpang-3", "ramp-r1") for zone in zones)
        if self._speeding and self._speeding[0][0] <= self._t and moving_kmh >= 15.0 and open_road:
            self._speeding_until = self._t + self._speeding.pop(0)[1]
        if self._brakes and self._brakes[0] <= self._t and moving_kmh >= 25.0 and not zones:
            self._brakes.pop(0)
            self._brake_until = self._t + 1.6
        if self._stops and self._stops[0][0] <= self._t and on_ramp and moving_kmh > 5.0:
            self._stop_until = self._t + self._stops.pop(0)[1]

    def _target_kmh(self, zones: list[Zone], remaining_m: float) -> float:
        limit = _limit(zones)
        on_ramp = any(zone.id == "ramp-r1" for zone in zones)
        target = limit - (5.0 if self._outbound and on_ramp else 2.0)
        if self._t < self._speeding_until:
            target = limit + 9.0
        if self._t < self._stop_until and on_ramp:
            return 0.0
        stopping = math.sqrt(2.0 * BRAKE_MS2 * 0.6 * max(0.0, remaining_m)) * KMH
        return max(CRAWL_KMH if target > 0.0 else 0.0, min(target, stopping))

    def _step(self) -> tuple[Point, float, float, float]:
        dt = 1.0 / HZ
        if self._t < self._dwell_until:
            point, heading = point_along(self._path, self._s if self._outbound else self._length - self._s)
            parked = (point[0] + self._bay[0], point[1] + self._bay[1])
            return parked, (heading if self._outbound else (heading + 180.0) % 360.0), 0.0, 0.0
        along = self._s if self._outbound else self._length - self._s
        point, heading = point_along(self._path, along)
        heading = heading if self._outbound else (heading + 180.0) % 360.0
        zones = _zones_at(point)
        ahead, _ = point_along(self._path, along + (LOOK_AHEAD_M if self._outbound else -LOOK_AHEAD_M))
        upcoming = zones + [zone for zone in _zones_at(ahead) if zone not in zones]
        self._arm(zones)
        target = self._target_kmh(upcoming, self._length - self._s) / KMH
        if self._t < self._brake_until:
            accel = -0.36 * G
        else:
            accel = max(-BRAKE_MS2, min(ACCEL_MS2, (target - self._speed) / dt))
        self._speed = max(0.0, self._speed + accel * dt)
        self._s += self._speed * dt
        if self._s >= self._length:
            self._s, self._speed = 0.0, 0.0
            self._dwell_until = self._t + (self._script.dump_s if self._outbound else self._script.load_s)
            self._outbound = not self._outbound
        grade = sum(zone.grade_along(heading) for zone in zones)
        return point, heading, accel, grade

    def samples(self, end_t: float) -> Iterator[TelemetrySample]:
        while self._t < end_t:
            point, heading, accel, grade = self._step()
            in_pit = point_in_polygon(point, DEMO_SITE.pit_outline)
            accuracy = float(self._rng.uniform(9.0, 22.0) if in_pit else self._rng.uniform(2.5, 5.0))
            noisy = (
                point[0] + float(self._rng.normal(0, accuracy / 3)),
                point[1] + float(self._rng.normal(0, accuracy / 3)),
            )
            lat, lon = to_latlon(noisy[0], noisy[1], DEMO_SITE.origin_lat, DEMO_SITE.origin_lon)
            measured = accel / G + math.sin(math.atan(grade)) + float(self._rng.normal(0, 0.015))
            speed = max(0.0, self._speed * KMH + float(self._rng.normal(0, 0.3)))
            yield TelemetrySample(self._t, lat, lon, round(accuracy, 1), round(speed, 2), round(heading, 1), measured)
            self._t += 1.0 / HZ
