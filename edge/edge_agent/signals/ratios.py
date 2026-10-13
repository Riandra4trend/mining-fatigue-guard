"""Eye aspect ratio (EAR) and mouth aspect ratio (MAR) from keypoints.

EAR follows Soukupova and Cech (2016): the two vertical lid distances over twice the corner-to-corner width. It is
scale invariant, so the distance to the camera does not matter, but it still varies by face, eyewear and camera
angle, which is why the pipeline judges it against a per-operator baseline instead of a fixed threshold. The points
are few, so plain float arithmetic is several times faster here than vectorised numpy calls.
"""

from __future__ import annotations

import math

from ..landmarks.types import EYE_POINTS, MOUTH_POINTS, FloatArray

MIN_WIDTH_PX = 1e-6


def eye_aspect_ratio(eye: FloatArray) -> float | None:
    """``(|p2 - p6| + |p3 - p5|) / (2 |p1 - p4|)``; ``None`` when the eye has collapsed to a point."""
    if eye.shape != (EYE_POINTS, 2):
        raise ValueError("an eye needs six points")
    p = eye.tolist()
    width = math.dist(p[0], p[3])
    if width < MIN_WIDTH_PX:
        return None
    return (math.dist(p[1], p[5]) + math.dist(p[2], p[4])) / (2.0 * width)


def mouth_aspect_ratio(mouth: FloatArray) -> float | None:
    """Mean of the three inner-lip gaps over the inner mouth width."""
    if mouth.shape != (MOUTH_POINTS, 2):
        raise ValueError("a mouth needs eight points")
    p = mouth.tolist()
    width = math.dist(p[0], p[1])
    if width < MIN_WIDTH_PX:
        return None
    gaps = math.dist(p[2], p[5]) + math.dist(p[3], p[6]) + math.dist(p[4], p[7])
    return gaps / 3.0 / width


def combined_ear(left: FloatArray, right: FloatArray) -> float | None:
    """Mean EAR of both eyes, weighted by their pixel width.

    When the head turns, the far eye is foreshortened and its landmarks are the least reliable, so the nearer and
    wider eye counts for more.
    """
    left_ear, right_ear = eye_aspect_ratio(left), eye_aspect_ratio(right)
    if left_ear is None or right_ear is None:
        return left_ear if right_ear is None else right_ear
    left_w = math.dist(left[0].tolist(), left[3].tolist())
    right_w = math.dist(right[0].tolist(), right[3].tolist())
    return (left_ear * left_w + right_ear * right_w) / (left_w + right_w)
