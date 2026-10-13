"""A synthetic open-pit coal mine, "Pit Bukit Merah", used by the demo seed, the simulator and the tests.

The layout is invented: one ramp at a 10 percent design grade out of the pit floor, two loading points, a rim road to
an intersection, a ROM crusher, a waste dump and a workshop. Nothing here describes a real site.
"""

from __future__ import annotations

import math

from .enums import ZoneKind
from .geometry import Point, heading_deg
from .site import MapLabel, Road, SiteLayout, Zone

ORIGIN_LAT = -0.65
ORIGIN_LON = 117.30
RAMP_BOTTOM: Point = (520.0, 260.0)
RAMP_TOP: Point = (900.0, 470.0)
SIMPANG: Point = (1060.0, 520.0)
CRUSHER: Point = (1450.0, 820.0)
DUMP: Point = (1420.0, 200.0)
LOADING_A: Point = (250.0, 250.0)
LOADING_B: Point = (440.0, 120.0)
WORKSHOP: Point = (300.0, 895.0)
RAMP_HALF_WIDTH_M = 18.0
RAMP_GRADE_PCT = 10.0


def corridor(start: Point, end: Point, half_width: float) -> list[Point]:
    """A rectangle of ``2 * half_width`` metres around the segment from ``start`` to ``end``."""
    length = math.dist(start, end)
    ux, uy = (end[0] - start[0]) / length, (end[1] - start[1]) / length
    nx, ny = -uy * half_width, ux * half_width
    return [
        (start[0] + nx, start[1] + ny),
        (end[0] + nx, end[1] + ny),
        (end[0] - nx, end[1] - ny),
        (start[0] - nx, start[1] - ny),
    ]


def box(center: Point, half_x: float, half_y: float) -> list[Point]:
    cx, cy = center
    return [
        (cx - half_x, cy - half_y),
        (cx + half_x, cy - half_y),
        (cx + half_x, cy + half_y),
        (cx - half_x, cy + half_y),
    ]


ZONES = [
    Zone(
        id="ramp-r1",
        name="Ramp R1",
        kind=ZoneKind.RAMP,
        polygon=corridor(RAMP_BOTTOM, RAMP_TOP, RAMP_HALF_WIDTH_M),
        speed_limit_kmh=20,
        no_stop=True,
        grade_pct=RAMP_GRADE_PCT,
        ascent_heading_deg=round(heading_deg(RAMP_BOTTOM, RAMP_TOP), 1),
        label_at=(640.0, 440.0),
    ),
    Zone(
        id="simpang-3",
        name="Simpang 3",
        kind=ZoneKind.INTERSECTION,
        polygon=box(SIMPANG, 30, 30),
        speed_limit_kmh=25,
        no_stop=True,
        label_at=(1080.0, 610.0),
    ),
    Zone(
        id="crusher",
        name="ROM crusher",
        kind=ZoneKind.CRUSHER,
        polygon=box(CRUSHER, 60, 50),
        speed_limit_kmh=10,
        label_at=(1450.0, 925.0),
    ),
    Zone(
        id="waste-dump",
        name="Waste dump",
        kind=ZoneKind.DUMP,
        polygon=box(DUMP, 100, 70),
        speed_limit_kmh=20,
        label_at=(1420.0, 330.0),
    ),
    Zone(
        id="loading-a",
        name="Loading A",
        kind=ZoneKind.LOADING,
        polygon=box(LOADING_A, 80, 60),
        speed_limit_kmh=15,
        label_at=(215.0, 345.0),
    ),
    Zone(
        id="loading-b",
        name="Loading B",
        kind=ZoneKind.LOADING,
        polygon=box(LOADING_B, 60, 50),
        speed_limit_kmh=15,
        label_at=(560.0, 120.0),
    ),
    Zone(
        id="workshop",
        name="Workshop",
        kind=ZoneKind.WORKSHOP,
        polygon=box(WORKSHOP, 80, 55),
        speed_limit_kmh=10,
    ),
]

ROADS = [
    Road(id="floor-a", name="Pit floor road A", points=[(330.0, 250.0), (430.0, 255.0), RAMP_BOTTOM]),
    Road(id="floor-b", name="Pit floor road B", points=[(470.0, 160.0), (490.0, 215.0), RAMP_BOTTOM]),
    Road(id="ramp-r1", name="Ramp R1", points=[RAMP_BOTTOM, RAMP_TOP]),
    Road(id="rim", name="Rim road", points=[RAMP_TOP, SIMPANG]),
    Road(id="crusher-road", name="Crusher road", points=[SIMPANG, (1250.0, 680.0), (1400.0, 790.0), CRUSHER]),
    Road(id="dump-road", name="Dump road", points=[SIMPANG, (1250.0, 330.0), (1360.0, 230.0), DUMP]),
    Road(id="workshop-road", name="Workshop road", points=[RAMP_TOP, (700.0, 700.0), (380.0, 880.0), WORKSHOP]),
]

LABELS = [
    MapLabel(text="Pit floor", at=(330.0, 150.0)),
    MapLabel(text="EX-01", at=(200.0, 225.0)),
    MapLabel(text="EX-02", at=(420.0, 95.0)),
]

PIT_OUTLINE: list[Point] = [(130.0, 30.0), (560.0, 20.0), (720.0, 250.0), (640.0, 400.0), (160.0, 380.0)]

DEMO_SITE = SiteLayout(
    id="bukit-merah",
    name="Pit Bukit Merah",
    origin_lat=ORIGIN_LAT,
    origin_lon=ORIGIN_LON,
    bounds=((100.0, 0.0), (1600.0, 1000.0)),
    zones=ZONES,
    roads=ROADS,
    labels=LABELS,
    pit_outline=PIT_OUTLINE,
)
