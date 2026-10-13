"""Site layout: zones with their rules and the roads drawn on the pit map, in site metres (see ``geometry``)."""

from __future__ import annotations

import math

from pydantic import BaseModel, ConfigDict, Field, field_validator

from .enums import ZoneKind
from .geometry import Point

MIN_POLYGON_POINTS = 3


class Zone(BaseModel):
    model_config = ConfigDict(frozen=True)

    id: str = Field(min_length=1, max_length=40)
    name: str = Field(min_length=1, max_length=80)
    kind: ZoneKind
    polygon: list[Point]
    speed_limit_kmh: float | None = Field(default=None, gt=0, le=80)
    no_stop: bool = False
    grade_pct: float = Field(default=0.0, ge=0, le=20, description="Design grade of a ramp, from the survey")
    ascent_heading_deg: float | None = Field(default=None, ge=0, lt=360, description="Heading of uphill travel")
    label_at: Point | None = Field(default=None, description="Where the map writes the zone name, if not its centre")

    @field_validator("polygon")
    @classmethod
    def _closed_area(cls, polygon: list[Point]) -> list[Point]:
        if len(polygon) < MIN_POLYGON_POINTS:
            raise ValueError("a zone polygon needs at least three points")
        return polygon

    def grade_along(self, heading_deg: float) -> float:
        """Signed grade (rise over run) for travel at ``heading_deg``: positive uphill, negative downhill."""
        if self.ascent_heading_deg is None or self.grade_pct == 0.0:
            return 0.0
        return self.grade_pct / 100.0 * math.cos(math.radians(heading_deg - self.ascent_heading_deg))


class Road(BaseModel):
    model_config = ConfigDict(frozen=True)

    id: str
    name: str
    points: list[Point]


class MapLabel(BaseModel):
    model_config = ConfigDict(frozen=True)

    text: str
    at: Point


class SiteLayout(BaseModel):
    model_config = ConfigDict(frozen=True)

    id: str
    name: str
    origin_lat: float = Field(ge=-90, le=90)
    origin_lon: float = Field(ge=-180, le=180)
    bounds: tuple[Point, Point]
    zones: list[Zone]
    roads: list[Road] = []
    labels: list[MapLabel] = []
    pit_outline: list[Point] = []

    def zone(self, zone_id: str) -> Zone | None:
        return next((zone for zone in self.zones if zone.id == zone_id), None)
