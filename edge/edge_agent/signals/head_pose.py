"""Head pose from six landmarks with OpenCV ``solvePnP`` against a generic 3D face model.

SQPnP is used rather than the iterative solver: it is globally optimal, needs no starting guess and, measured on
synthetic landmarks with half a pixel of noise, was both more accurate and about four times faster here. The generic
model never matches an individual face exactly, so absolute angles carry a per-operator offset; the fatigue rules only
use angles relative to the forward pose measured during calibration, which removes that offset.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import cv2
import numpy as np

from ..landmarks.face_model import POSE_MODEL_MM
from ..landmarks.types import FloatArray

GIMBAL_EPSILON = 1e-6
NO_DISTORTION = np.zeros(4)


@dataclass(frozen=True, slots=True)
class HeadPose:
    """Degrees. Positive pitch looks up, positive yaw turns the nose to the image right."""

    pitch: float
    yaw: float
    roll: float


def camera_matrix(width: int, height: int) -> FloatArray:
    """A pinhole camera with the focal length approximated by the image width (no intrinsic calibration)."""
    focal = float(width)
    return np.array([[focal, 0.0, width / 2.0], [0.0, focal, height / 2.0], [0.0, 0.0, 1.0]], dtype=np.float64)


def euler_from_matrix(rotation: FloatArray) -> HeadPose:
    """Inverts ``Rz(roll) @ Ry(-yaw) @ Rx(-pitch)``, the composition the face model rotates with."""
    sy = math.hypot(rotation[0, 0], rotation[1, 0])
    if sy > GIMBAL_EPSILON:
        ax = math.atan2(rotation[2, 1], rotation[2, 2])
        az = math.atan2(rotation[1, 0], rotation[0, 0])
    else:
        ax = math.atan2(-rotation[1, 2], rotation[1, 1])
        az = 0.0
    ay = math.atan2(-rotation[2, 0], sy)
    return HeadPose(pitch=-math.degrees(ax), yaw=-math.degrees(ay), roll=math.degrees(az))


class HeadPoseEstimator:
    def __init__(self) -> None:
        self._size: tuple[int, int] | None = None
        self._matrix: FloatArray = camera_matrix(640, 480)

    def estimate(self, pose_points: FloatArray, image_size: tuple[int, int]) -> HeadPose | None:
        if self._size != image_size:
            self._size = image_size
            self._matrix = camera_matrix(*image_size)
        image_points = np.ascontiguousarray(pose_points, dtype=np.float64).reshape(-1, 1, 2)
        ok, rvec, tvec = cv2.solvePnP(
            POSE_MODEL_MM, image_points, self._matrix, NO_DISTORTION, flags=cv2.SOLVEPNP_SQPNP
        )
        if not ok or float(tvec[2, 0]) <= 0.0:
            return None
        rotation, _ = cv2.Rodrigues(rvec)
        return euler_from_matrix(np.asarray(rotation, dtype=np.float64))
