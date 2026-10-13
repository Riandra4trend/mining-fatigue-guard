"""Downloads the model files into the git-ignored ``models/`` folder and checks each one against a pinned SHA-256.

* ``face_landmarker.task``: MediaPipe Face Landmarker, float16 bundle version 1 (face detector, Face Mesh V2 and
  blendshapes) from the official MediaPipe model storage. Apache License 2.0, as stated in the Face Mesh V2 model card.
  The same card lists human life-critical decisions as out of scope, which is why the pipeline treats it as a
  replaceable prototype component behind ``LandmarkProvider``
* ``yolox_nano.onnx``: YOLOX-Nano trained on COCO, from the official YOLOX release 0.1.1rc0. Apache License 2.0 (the
  YOLOX repository licence). Used only for its "cell phone" class. Ultralytics YOLO weights are deliberately not used,
  because they are AGPL-3.0 licensed

Run with ``npm run models`` or ``uv run python scripts/download_models.py``. The tests and the demo do not need either
file: the synthetic landmark stream and the synthetic object detector drive the whole pipeline.
"""

from __future__ import annotations

import hashlib
import sys
import urllib.request
from dataclasses import dataclass
from pathlib import Path

MODELS_DIR = Path(__file__).resolve().parents[1] / "models"
CHUNK = 1 << 16


@dataclass(frozen=True, slots=True)
class ModelFile:
    name: str
    url: str
    sha256: str
    max_bytes: int


MODELS = (
    ModelFile(
        "face_landmarker.task",
        "https://storage.googleapis.com/mediapipe-models/face_landmarker/face_landmarker/float16/1/face_landmarker.task",
        "64184e229b263107bc2b804c6625db1341ff2bb731874b0bcc2fe6544e0bc9ff",
        20 * 1024 * 1024,
    ),
    ModelFile(
        "yolox_nano.onnx",
        "https://github.com/Megvii-BaseDetection/YOLOX/releases/download/0.1.1rc0/yolox_nano.onnx",
        "c789161ed43c8269fcd4e67c67eeeb4e80c622da2eb296a20bc6007bd18a0b7d",
        20 * 1024 * 1024,
    ),
)


def sha256_of(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        while chunk := handle.read(CHUNK):
            digest.update(chunk)
    return digest.hexdigest()


def fetch(model: ModelFile) -> bool:
    target = MODELS_DIR / model.name
    if target.is_file():
        print(f"already present: {target.name} ({target.stat().st_size} bytes, sha256 {sha256_of(target)})")
        return True
    partial = target.with_suffix(target.suffix + ".part")
    total = 0
    with urllib.request.urlopen(model.url, timeout=60) as response, partial.open("wb") as out:
        while chunk := response.read(CHUNK):
            total += len(chunk)
            if total > model.max_bytes:
                out.close()
                partial.unlink(missing_ok=True)
                print(f"{model.name}: download larger than expected, aborted", file=sys.stderr)
                return False
            out.write(chunk)
    digest = sha256_of(partial)
    if model.sha256 and digest != model.sha256:
        partial.unlink(missing_ok=True)
        print(f"{model.name}: checksum mismatch ({digest}), file removed", file=sys.stderr)
        return False
    partial.replace(target)
    print(f"saved {target.name} ({total} bytes, sha256 {digest})")
    return True


def main() -> int:
    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    results = [fetch(model) for model in MODELS]
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main())
