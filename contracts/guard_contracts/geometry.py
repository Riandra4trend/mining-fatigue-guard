"""Plane geometry in site coordinates: metres east (``x``) and north (``y``) of the site origin.

A pit is a few kilometres across, so an equirectangular projection around the origin is accurate to well under a
metre there, which is far below GNSS error, and it keeps every zone test in plain metres.
"""

from __future__ import annotations

import math
from collections.abc import Sequence

Point = tuple[float, float]

METRES_PER_DEGREE_LAT = 110_574.0
METRES_PER_DEGREE_LON_EQUATOR = 111_320.0


def to_local(lat: float, lon: float, origin_lat: float, origin_lon: float) -> Point:
    x = (lon - origin_lon) * METRES_PER_DEGREE_LON_EQUATOR * math.cos(math.radians(origin_lat))
    y = (lat - origin_lat) * METRES_PER_DEGREE_LAT
    return (x, y)


def to_latlon(x: float, y: float, origin_lat: float, origin_lon: float) -> Point:
    lat = origin_lat + y / METRES_PER_DEGREE_LAT
    lon = origin_lon + x / (METRES_PER_DEGREE_LON_EQUATOR * math.cos(math.radians(origin_lat)))
    return (lat, lon)


def point_in_polygon(point: Point, polygon: Sequence[Point]) -> bool:
    """Ray casting; a point exactly on an edge may fall either way, which the zone buffer makes irrelevant."""
    x, y = point
    inside = False
    count = len(polygon)
    for index in range(count):
        x1, y1 = polygon[index]
        x2, y2 = polygon[(index + 1) % count]
        if (y1 > y) != (y2 > y):
            crossing_x = x1 + (y - y1) * (x2 - x1) / (y2 - y1)
            if x < crossing_x:
                inside = not inside
    return inside


def distance_to_segment(point: Point, start: Point, end: Point) -> float:
    px, py = point
    ax, ay = start
    bx, by = end
    dx, dy = bx - ax, by - ay
    length_sq = dx * dx + dy * dy
    if length_sq == 0.0:
        return math.hypot(px - ax, py - ay)
    t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / length_sq))
    return math.hypot(px - (ax + t * dx), py - (ay + t * dy))


def signed_distance(point: Point, polygon: Sequence[Point]) -> float:
    """Distance to the polygon boundary in metres: negative inside, positive outside."""
    count = len(polygon)
    nearest = min(distance_to_segment(point, polygon[i], polygon[(i + 1) % count]) for i in range(count))
    return -nearest if point_in_polygon(point, polygon) else nearest


def polyline_length(points: Sequence[Point]) -> float:
    return sum(math.dist(points[i], points[i + 1]) for i in range(len(points) - 1))


def heading_deg(start: Point, end: Point) -> float:
    """Compass heading from ``start`` to ``end``: 0 is north, 90 is east."""
    return math.degrees(math.atan2(end[0] - start[0], end[1] - start[1])) % 360.0


def point_along(points: Sequence[Point], distance: float) -> tuple[Point, float]:
    """The point ``distance`` metres along a polyline and the heading of the segment it lies on."""
    remaining = max(0.0, distance)
    for index in range(len(points) - 1):
        start, end = points[index], points[index + 1]
        segment = math.dist(start, end)
        if remaining <= segment or index == len(points) - 2:
            t = 0.0 if segment == 0.0 else min(1.0, remaining / segment)
            point = (start[0] + t * (end[0] - start[0]), start[1] + t * (end[1] - start[1]))
            return point, heading_deg(start, end)
        remaining -= segment
    return points[-1], 0.0
