"""A parametric 3D face projected through a pinhole camera, used by the synthetic landmark stream and the tests.

Coordinates follow OpenCV's camera convention: x to the image right, y down, z away from the camera, in millimetres
with the nose tip at the origin. The six pose points are the generic model the head pose estimator also uses, so the
estimator can be checked against poses that are known exactly. Eye lids and lips move with ``eye_openness`` and
``mouth_open``, which is how blinks, microsleeps and yawns appear in the landmark stream.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from .types import FaceKeypoints, FloatArray

POSE_MODEL_MM: FloatArray = np.array(
    [
        (0.0, 0.0, 0.0),
        (0.0, 63.6, 12.5),
        (-43.3, -32.7, 26.0),
        (43.3, -32.7, 26.0),
        (-28.9, 28.9, 24.1),
        (28.9, 28.9, 24.1),
    ],
    dtype=np.float64,
)
EYE_LINE_Y_MM = -32.7
EYE_OUTER_X_MM = 43.3
EYE_CORNER_Z_MM = 26.0
LID_Z_MM = 23.0
UPPER_LID_SHARE = 0.6
MOUTH_LINE_Y_MM = 28.9
MOUTH_Z_MM = 21.0
CHIN_INDEX = 1
JAW_DROP_SHARE = 0.5


@dataclass(frozen=True, slots=True)
class FaceShape:
    eye_width_mm: float = 30.0
    eye_open_gap_mm: float = 9.0
    eye_closed_gap_mm: float = 2.0
    mouth_width_mm: float = 44.0
    mouth_closed_gap_mm: float = 1.5
    mouth_yawn_gap_mm: float = 40.0
    depth_factor: float = 1.0
    scale: float = 1.0


@dataclass(frozen=True, slots=True)
class Camera:
    width: int = 640
    height: int = 480
    focal_px: float = 640.0
    distance_mm: float = 480.0
    offset_px: tuple[float, float] = (0.0, 0.0)

    def matrix(self) -> FloatArray:
        return np.array(
            [[self.focal_px, 0.0, self.width / 2.0], [0.0, self.focal_px, self.height / 2.0], [0.0, 0.0, 1.0]],
            dtype=np.float64,
        )


@dataclass(frozen=True, slots=True)
class FacePose:
    """Degrees. Positive pitch looks up, positive yaw turns the nose to the image right."""

    pitch: float = 0.0
    yaw: float = 0.0
    roll: float = 0.0


def rotation_matrix(pose: FacePose) -> FloatArray:
    """``Rz(roll) @ Ry(-yaw) @ Rx(-pitch)``, the composition :func:`signals.head_pose.euler_from_matrix` inverts."""
    ax, ay, az = math.radians(-pose.pitch), math.radians(-pose.yaw), math.radians(pose.roll)
    cx, sx, cy, sy, cz, sz = math.cos(ax), math.sin(ax), math.cos(ay), math.sin(ay), math.cos(az), math.sin(az)
    return np.array(
        [
            [cz * cy, cz * sy * sx - sz * cx, cz * sy * cx + sz * sx],
            [sz * cy, sz * sy * sx + cz * cx, sz * sy * cx - cz * sx],
            [-sy, cy * sx, cy * cx],
        ],
        dtype=np.float64,
    )


def _eye(shape: FaceShape, side: float, openness: float) -> FloatArray:
    gap = shape.eye_closed_gap_mm + (shape.eye_open_gap_mm - shape.eye_closed_gap_mm) * openness
    outer_x = side * EYE_OUTER_X_MM
    inner_x = outer_x - side * shape.eye_width_mm
    lid_outer_x = outer_x - side * shape.eye_width_mm / 3.0
    lid_inner_x = outer_x - side * 2.0 * shape.eye_width_mm / 3.0
    upper_y = EYE_LINE_Y_MM - UPPER_LID_SHARE * gap
    lower_y = EYE_LINE_Y_MM + (1.0 - UPPER_LID_SHARE) * gap
    return np.array(
        [
            (outer_x, EYE_LINE_Y_MM, EYE_CORNER_Z_MM),
            (lid_outer_x, upper_y, LID_Z_MM),
            (lid_inner_x, upper_y, LID_Z_MM),
            (inner_x, EYE_LINE_Y_MM, EYE_CORNER_Z_MM - 2.0),
            (lid_inner_x, lower_y, LID_Z_MM),
            (lid_outer_x, lower_y, LID_Z_MM),
        ],
        dtype=np.float64,
    )


def _mouth(shape: FaceShape, mouth_open: float) -> FloatArray:
    gap = shape.mouth_closed_gap_mm + (shape.mouth_yawn_gap_mm - shape.mouth_closed_gap_mm) * mouth_open
    half = shape.mouth_width_mm / 2.0
    upper, lower = MOUTH_LINE_Y_MM - gap / 2.0, MOUTH_LINE_Y_MM + gap / 2.0
    xs = (-half / 2.0, 0.0, half / 2.0)
    corners = [(-half, MOUTH_LINE_Y_MM, MOUTH_Z_MM + 1.0), (half, MOUTH_LINE_Y_MM, MOUTH_Z_MM + 1.0)]
    return np.array(
        corners + [(x, upper, MOUTH_Z_MM) for x in xs] + [(x, lower, MOUTH_Z_MM) for x in xs],
        dtype=np.float64,
    )


def face_points(shape: FaceShape, eye_openness: float, mouth_open: float) -> FloatArray:
    """All 26 model points: left eye, right eye, mouth, then the six pose points (chin lowered by the jaw)."""
    pose = POSE_MODEL_MM.copy()
    jaw = (shape.mouth_yawn_gap_mm - shape.mouth_closed_gap_mm) * mouth_open * JAW_DROP_SHARE
    pose[CHIN_INDEX, 1] += jaw
    points = np.vstack(
        [_eye(shape, -1.0, eye_openness), _eye(shape, 1.0, eye_openness), _mouth(shape, mouth_open), pose]
    )
    points[:, 2] *= shape.depth_factor
    return np.asarray(points * shape.scale, dtype=np.float64)


def project(points: FloatArray, pose: FacePose, camera: Camera) -> FloatArray:
    z = camera.distance_mm
    world = points @ rotation_matrix(pose).T
    world[:, 0] += camera.offset_px[0] * z / camera.focal_px
    world[:, 1] += camera.offset_px[1] * z / camera.focal_px
    world[:, 2] += z
    pixels = camera.focal_px * world[:, :2] / world[:, 2:3]
    pixels[:, 0] += camera.width / 2.0
    pixels[:, 1] += camera.height / 2.0
    return pixels


def render_keypoints(
    shape: FaceShape, pose: FacePose, camera: Camera, eye_openness: float, mouth_open: float
) -> FaceKeypoints:
    pixels = project(face_points(shape, eye_openness, mouth_open), pose, camera)
    return FaceKeypoints(
        left_eye=pixels[0:6],
        right_eye=pixels[6:12],
        mouth=pixels[12:20],
        pose=pixels[20:26],
        image_size=(camera.width, camera.height),
    )


class FaceRenderer:
    """Projects one face fast enough for hours of 15 fps synthetic video.

    Every model point moves linearly with eye openness and mouth opening, so the points are precomputed as a base
    plus two direction vectors and each frame costs a few small array operations.
    """

    def __init__(self, shape: FaceShape, camera: Camera) -> None:
        self.shape = shape
        self.camera = camera
        base = face_points(shape, 0.0, 0.0)
        self._base = base
        self._eyes = face_points(shape, 1.0, 0.0) - base
        self._mouth = face_points(shape, 0.0, 1.0) - base

    def render(
        self, pose: FacePose, eye_openness: float, mouth_open: float, noise: FloatArray | None = None
    ) -> FaceKeypoints:
        points = self._base + eye_openness * self._eyes + mouth_open * self._mouth
        pixels = project(points, pose, self.camera)
        if noise is not None:
            pixels = pixels + noise
        return FaceKeypoints(
            left_eye=pixels[0:6],
            right_eye=pixels[6:12],
            mouth=pixels[12:20],
            pose=pixels[20:26],
            image_size=(self.camera.width, self.camera.height),
        )
