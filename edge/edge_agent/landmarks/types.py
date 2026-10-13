"""Frames, face keypoints and the two interfaces the pipeline depends on: a frame source and a landmark provider.

The signal math only sees :class:`FaceKeypoints`, a few named point groups in image pixels, so a real MediaPipe
mesh and the synthetic landmark stream drive exactly the same code.
"""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass
from typing import Protocol

import numpy as np
from numpy.typing import NDArray

FloatArray = NDArray[np.float64]
ImageArray = NDArray[np.uint8]

EYE_POINTS = 6
MOUTH_POINTS = 8
POSE_POINTS = 6


@dataclass(frozen=True, slots=True)
class FaceKeypoints:
    """Point groups in pixels.

    * eyes, 6 points each: outer corner, upper outer, upper inner, inner corner, lower inner, lower outer
    * mouth, 8 points: left and right inner corners, three upper inner lip points, the three lower points below them
    * pose, 6 points: nose tip, chin, left and right outer eye corners, left and right mouth corners
    """

    left_eye: FloatArray
    right_eye: FloatArray
    mouth: FloatArray
    pose: FloatArray
    image_size: tuple[int, int]

    def bounding_box(self) -> tuple[float, float, float, float]:
        points = np.vstack([self.left_eye, self.right_eye, self.mouth, self.pose])
        x_min, y_min = points.min(axis=0)
        x_max, y_max = points.max(axis=0)
        return float(x_min), float(y_min), float(x_max), float(y_max)


Box = tuple[float, float, float, float]


@dataclass(frozen=True, slots=True)
class Detection:
    """One detected object: a COCO label, the detector's confidence and a box (x0, y0, x1, y1) in image pixels."""

    label: str
    score: float
    box: Box


@dataclass(frozen=True, slots=True)
class Frame:
    """One camera frame. ``t`` is seconds on the stream clock; ``image`` is BGR pixels when the source has them.

    A synthetic frame has no pixels; it carries the keypoints and the objects a detector would have found instead.
    """

    t: float
    image: ImageArray | None = None
    synthetic: FaceKeypoints | None = None
    objects: tuple[Detection, ...] = ()


class FrameSource(Protocol):
    fps: float

    def frames(self) -> Iterator[Frame]: ...

    def close(self) -> None: ...


class LandmarkProvider(Protocol):
    def detect(self, frame: Frame) -> FaceKeypoints | None: ...

    def close(self) -> None: ...


class ObjectDetector(Protocol):
    def detect(self, frame: Frame) -> list[Detection] | None:
        """Objects in the frame, or ``None`` when the detector could not run on it (no pixels)."""
        ...

    def close(self) -> None: ...
