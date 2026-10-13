"""Where the optional model files live. ``scripts/download_models.py`` fetches them; nothing else downloads anything."""

from __future__ import annotations

from pathlib import Path

MODELS_DIR = Path("models")
FACE_LANDMARKER = MODELS_DIR / "face_landmarker.task"
OBJECT_DETECTOR = MODELS_DIR / "yolox_nano.onnx"


class ModelMissingError(FileNotFoundError):
    """A model file is not on disk; run ``npm run models`` to download it."""
