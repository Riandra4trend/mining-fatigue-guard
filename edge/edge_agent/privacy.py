"""Snapshots under the site's privacy policy. No continuous video ever leaves the cab.

``off`` (the default) sends no image at all. ``blurred`` sends one small JPEG with the face region blurred beyond
recognition, so a supervisor can see the cab situation (posture, a phone, a blocked camera) without identifying
anyone. ``evidence`` skips the blur and must be switched on explicitly by site policy. When no face was located, the
whole image is blurred, because a blur that misses the face protects nobody.
"""

from __future__ import annotations

import base64

import cv2
import numpy as np

from guard_contracts.enums import SnapshotPolicy
from guard_contracts.events import Snapshot

from .landmarks.types import FaceKeypoints, ImageArray

MAX_WIDTH = 320
JPEG_QUALITY = 70
FACE_MARGIN = 0.6
BLUR_SHARE = 0.35
PIXELATE_BLOCK = 8


def downscale(image: ImageArray, max_width: int = MAX_WIDTH) -> tuple[ImageArray, float]:
    height, width = image.shape[:2]
    if width <= max_width:
        return image.copy(), 1.0
    factor = max_width / width
    resized = cv2.resize(image, (max_width, max(1, round(height * factor))), interpolation=cv2.INTER_AREA)
    return np.asarray(resized, dtype=np.uint8), factor


def _blur_region(image: ImageArray, x0: int, y0: int, x1: int, y1: int) -> None:
    region = image[y0:y1, x0:x1]
    if region.size == 0:
        return
    height, width = region.shape[:2]
    small = cv2.resize(region, (max(1, width // PIXELATE_BLOCK), max(1, height // PIXELATE_BLOCK)))
    blocky = cv2.resize(small, (width, height), interpolation=cv2.INTER_NEAREST)
    kernel = max(3, int(max(width, height) * BLUR_SHARE) | 1)
    image[y0:y1, x0:x1] = cv2.GaussianBlur(blocky, (kernel, kernel), 0)


def face_box(keypoints: FaceKeypoints, factor: float, shape: tuple[int, ...]) -> tuple[int, int, int, int]:
    x_min, y_min, x_max, y_max = keypoints.bounding_box()
    margin_x, margin_y = (x_max - x_min) * FACE_MARGIN, (y_max - y_min) * FACE_MARGIN
    height, width = shape[:2]
    return (
        max(0, int((x_min - margin_x) * factor)),
        max(0, int((y_min - margin_y * 1.5) * factor)),
        min(width, int((x_max + margin_x) * factor) + 1),
        min(height, int((y_max + margin_y) * factor) + 1),
    )


def make_snapshot(image: ImageArray | None, keypoints: FaceKeypoints | None, policy: SnapshotPolicy) -> Snapshot | None:
    if policy == SnapshotPolicy.OFF or image is None:
        return None
    small, factor = downscale(image)
    blurred = policy != SnapshotPolicy.EVIDENCE
    if blurred:
        height, width = small.shape[:2]
        box = (0, 0, width, height) if keypoints is None else face_box(keypoints, factor, small.shape)
        _blur_region(small, *box)
    ok, encoded = cv2.imencode(".jpg", small, [cv2.IMWRITE_JPEG_QUALITY, JPEG_QUALITY])
    if not ok:
        return None
    height, width = small.shape[:2]
    return Snapshot(
        jpeg_base64=base64.b64encode(encoded.tobytes()).decode("ascii"), width=width, height=height, blurred=blurred
    )
