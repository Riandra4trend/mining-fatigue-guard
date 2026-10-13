"""MediaPipe Face Landmarker (Tasks API) behind the ``LandmarkProvider`` interface.

The model file is downloaded by ``scripts/download_models.py`` into the git-ignored ``models/`` folder. MediaPipe is
imported only when this provider is built, so the agent, the tests and the demo run without it. The indices pick
the named point groups out of MediaPipe's 478-point face mesh.
"""

from __future__ import annotations

from pathlib import Path

import cv2
import numpy as np

from ..model_files import ModelMissingError
from .types import FaceKeypoints, Frame

__all__ = ["LEFT_EYE", "MOUTH", "POSE", "RIGHT_EYE", "MediaPipeLandmarkProvider", "ModelMissingError"]

LEFT_EYE = (33, 160, 158, 133, 153, 144)
RIGHT_EYE = (263, 387, 385, 362, 380, 373)
MOUTH = (78, 308, 81, 13, 311, 178, 14, 402)
POSE = (1, 152, 33, 263, 61, 291)


class MediaPipeLandmarkProvider:
    def __init__(self, model_path: Path, min_confidence: float = 0.5) -> None:
        if not model_path.is_file():
            raise ModelMissingError(str(model_path))
        import mediapipe as mp
        from mediapipe.tasks.python import BaseOptions, vision

        self._mp = mp
        options = vision.FaceLandmarkerOptions(
            base_options=BaseOptions(model_asset_path=str(model_path)),
            running_mode=vision.RunningMode.VIDEO,
            num_faces=1,
            min_face_detection_confidence=min_confidence,
            min_face_presence_confidence=min_confidence,
            min_tracking_confidence=min_confidence,
        )
        self._landmarker = vision.FaceLandmarker.create_from_options(options)
        self._last_ms = -1

    def detect(self, frame: Frame) -> FaceKeypoints | None:
        if frame.image is None:
            return None
        height, width = frame.image.shape[:2]
        rgb = cv2.cvtColor(frame.image, cv2.COLOR_BGR2RGB)
        image = self._mp.Image(image_format=self._mp.ImageFormat.SRGB, data=rgb)
        timestamp_ms = max(self._last_ms + 1, int(frame.t * 1000))
        self._last_ms = timestamp_ms
        result = self._landmarker.detect_for_video(image, timestamp_ms)
        if not result.face_landmarks:
            return None
        mesh = result.face_landmarks[0]

        def group(indices: tuple[int, ...]) -> np.ndarray:
            return np.array([(mesh[i].x * width, mesh[i].y * height) for i in indices], dtype=np.float64)

        return FaceKeypoints(
            left_eye=group(LEFT_EYE),
            right_eye=group(RIGHT_EYE),
            mouth=group(MOUTH),
            pose=group(POSE),
            image_size=(width, height),
        )

    def close(self) -> None:
        self._landmarker.close()
