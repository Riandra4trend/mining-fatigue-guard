"""Builds the frame source, landmark provider and object detector an agent runs with, from the command line choice."""

from __future__ import annotations

import logging
from collections.abc import Iterator
from enum import StrEnum
from pathlib import Path

import numpy as np

from ..compliance.rules import TelemetrySample
from ..landmarks.behaviour import Act, Activity, Behaviour, BehaviourProfile
from ..landmarks.opencv_source import OpenCVFrameSource
from ..landmarks.schedule import schedule
from ..landmarks.synthetic import OperatorFace, SyntheticFrameSource, SyntheticLandmarkProvider
from ..landmarks.types import FrameSource, LandmarkProvider, ObjectDetector
from ..model_files import ModelMissingError
from ..objects.synthetic import SyntheticObjectDetector

log = logging.getLogger(__name__)

SYNTHETIC_FPS = 15.0
TELEMETRY_HZ = 5.0


class SourceKind(StrEnum):
    SYNTHETIC = "synthetic"
    WEBCAM = "webcam"
    VIDEO = "video"


def demo_behaviour(duration_s: float, seed: int) -> Behaviour:
    """A bench scenario: a nodding microsleep at 90 s, a look at the dashboard, a phone in the hand, a microsleep."""
    injected = [
        Activity(Act.MICROSLEEP, 90.0, 1.6, amplitude=18.0, nod=True),
        Activity(Act.LOOK_DOWN, 150.0, 3.2, amplitude=30.0),
        Activity(Act.PHONE, 200.0, 6.0, amplitude=14.0),
        Activity(Act.MICROSLEEP, 240.0, 0.9, amplitude=6.0),
    ]
    profile = BehaviourProfile()
    activities = schedule(profile, duration_s, np.random.default_rng(seed), [a for a in injected if a.end < duration_s])
    return Behaviour(activities, profile, seed)


def build_frames(kind: SourceKind, duration_s: float, seed: int, target: str | None = None) -> FrameSource:
    if kind == SourceKind.SYNTHETIC:
        return SyntheticFrameSource(demo_behaviour(duration_s, seed), OperatorFace(), SYNTHETIC_FPS, duration_s, seed)
    if kind == SourceKind.WEBCAM:
        return OpenCVFrameSource(int(target or "0"))
    if target is None:
        raise ValueError("a video source needs a file path")
    return OpenCVFrameSource(target)


def build_provider(kind: SourceKind, model_path: Path) -> LandmarkProvider:
    if kind == SourceKind.SYNTHETIC:
        return SyntheticLandmarkProvider()
    from ..landmarks.mediapipe_provider import MediaPipeLandmarkProvider

    return MediaPipeLandmarkProvider(model_path)


def build_detector(kind: SourceKind, model_path: Path) -> ObjectDetector | None:
    """The synthetic detector for synthetic frames; YOLOX for real ones, or none (phone detection off) without it."""
    if kind == SourceKind.SYNTHETIC:
        return SyntheticObjectDetector()
    try:
        from ..objects.yolox import YoloxDetector

        return YoloxDetector(model_path)
    except (ModelMissingError, ImportError):
        log.warning("phone detection is off: no object detector model", extra={"path": str(model_path)})
        return None


def steady_telemetry(duration_s: float, lat: float, lon: float, speed_kmh: float) -> Iterator[TelemetrySample]:
    """A truck holding speed on a level road, for bench runs without the fleet simulator."""
    count = int(duration_s * TELEMETRY_HZ)
    for index in range(count):
        yield TelemetrySample(index / TELEMETRY_HZ, lat, lon, 3.0, speed_kmh, 90.0, 0.0)
