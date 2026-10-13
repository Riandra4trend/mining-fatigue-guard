"""The MediaPipe provider loads the official model and answers through the same interface as the synthetic one.

There is no face in the repository to test with (synthetic data only), so this checks the wiring: the model loads,
video-mode timestamps stay increasing, and frames without a face come back as ``None``. Skipped without the model.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest

from edge_agent.landmarks.mediapipe_provider import (
    LEFT_EYE,
    MOUTH,
    POSE,
    RIGHT_EYE,
    MediaPipeLandmarkProvider,
    ModelMissingError,
)
from edge_agent.landmarks.types import Frame

MODEL = Path(__file__).resolve().parents[2] / "models" / "face_landmarker.task"
MESH_POINTS = 478


def test_point_groups_index_into_the_478_point_mesh() -> None:
    for group, size in ((LEFT_EYE, 6), (RIGHT_EYE, 6), (MOUTH, 8), (POSE, 6)):
        assert len(group) == size and all(0 <= index < MESH_POINTS for index in group)


def test_a_missing_model_is_reported_clearly(tmp_path: Path) -> None:
    with pytest.raises(ModelMissingError):
        MediaPipeLandmarkProvider(tmp_path / "absent.task")


@pytest.mark.mediapipe
@pytest.mark.skipif(not MODEL.is_file(), reason="run `npm run models` to download the Face Landmarker bundle")
def test_frames_without_a_face_return_none_through_the_real_model() -> None:
    provider = MediaPipeLandmarkProvider(MODEL)
    try:
        rng = np.random.default_rng(0)
        frames = [
            Frame(t=0.0, image=np.zeros((480, 640, 3), dtype=np.uint8)),
            Frame(t=0.0, image=rng.integers(0, 255, (480, 640, 3), dtype=np.uint8)),
            Frame(t=0.1, image=np.full((480, 640, 3), 128, dtype=np.uint8)),
            Frame(t=0.2, image=None),
        ]
        assert [provider.detect(frame) for frame in frames] == [None, None, None, None]
    finally:
        provider.close()
