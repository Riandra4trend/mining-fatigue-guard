"""Per-frame face signals: EAR, MAR and head pose, or an explicit "no face" sample."""

from __future__ import annotations

from dataclasses import dataclass

from ..landmarks.types import FaceKeypoints
from .head_pose import HeadPoseEstimator
from .ratios import combined_ear, mouth_aspect_ratio


@dataclass(frozen=True, slots=True)
class FaceSignals:
    t: float
    face: bool
    ear: float | None = None
    mar: float | None = None
    pitch: float | None = None
    yaw: float | None = None


class SignalExtractor:
    def __init__(self) -> None:
        self._pose = HeadPoseEstimator()

    def extract(self, t: float, keypoints: FaceKeypoints | None) -> FaceSignals:
        if keypoints is None:
            return FaceSignals(t=t, face=False)
        pose = self._pose.estimate(keypoints.pose, keypoints.image_size)
        return FaceSignals(
            t=t,
            face=True,
            ear=combined_ear(keypoints.left_eye, keypoints.right_eye),
            mar=mouth_aspect_ratio(keypoints.mouth),
            pitch=None if pose is None else pose.pitch,
            yaw=None if pose is None else pose.yaw,
        )
