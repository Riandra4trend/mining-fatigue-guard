"""YOLOX-Nano (Apache-2.0, COCO) through ONNX Runtime behind the ``ObjectDetector`` interface.

The exported model takes a 416 x 416 BGR image letterboxed with grey (114) and returns, per anchor, the box offsets
relative to its grid cell, the objectness and the 80 class scores (both already sigmoid-activated). Decoding adds the
grid cell, scales by the stride (8, 16, 32), multiplies objectness by the class score and keeps the best class, then
non-maximum suppression removes duplicates. Only the labels the caller asks for are returned, so the cab only pays
for decoding what it uses. ONNX Runtime is imported when the detector is built, so the tests and the demo never need it.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import cv2
import numpy as np
from numpy.typing import NDArray

from ..landmarks.types import Detection, FloatArray, Frame, ImageArray
from ..model_files import ModelMissingError
from .coco import COCO_LABELS, PHONE_LABEL

STRIDES = (8, 16, 32)
PAD_VALUE = 114
BOX_FIELDS = 4
OBJECTNESS = 4
FIRST_CLASS = 5
NMS_IOU = 0.45
CPU_THREADS = 2

Blob = NDArray[np.float32]


def letterbox(image: ImageArray, size: int) -> tuple[Blob, float]:
    """The image scaled to fit ``size`` x ``size`` without distortion, padded grey, as a 1 x 3 x size x size blob."""
    height, width = image.shape[:2]
    ratio = min(size / height, size / width)
    resized = cv2.resize(image, (int(width * ratio), int(height * ratio)), interpolation=cv2.INTER_LINEAR)
    canvas = np.full((size, size, 3), PAD_VALUE, dtype=np.uint8)
    canvas[: resized.shape[0], : resized.shape[1]] = resized
    blob = np.ascontiguousarray(canvas.transpose(2, 0, 1)[None], dtype=np.float32)
    return blob, float(ratio)


def anchor_grid(size: int) -> tuple[FloatArray, FloatArray]:
    """Each anchor's grid cell (x, y) and stride, in the order the model emits them."""
    cells: list[FloatArray] = []
    strides: list[FloatArray] = []
    for stride in STRIDES:
        count = size // stride
        ys, xs = np.meshgrid(np.arange(count), np.arange(count), indexing="ij")
        cells.append(np.stack((xs, ys), axis=-1).reshape(-1, 2).astype(np.float64))
        strides.append(np.full((count * count, 1), float(stride)))
    return np.concatenate(cells), np.concatenate(strides)


def decode(
    raw: FloatArray, ratio: float, size: int, score_floor: float, labels: frozenset[str] | None
) -> list[Detection]:
    """Detections in original image pixels from one image's raw output (anchors x (4 + 1 + 80))."""
    cells, strides = anchor_grid(size)
    if raw.shape[0] != cells.shape[0]:
        raise ValueError("the model output does not match the input size")
    centres = (raw[:, :2] + cells) * strides
    sizes = np.exp(np.clip(raw[:, 2:BOX_FIELDS], -10.0, 10.0)) * strides
    scores = raw[:, OBJECTNESS : OBJECTNESS + 1] * raw[:, FIRST_CLASS:]
    classes = scores.argmax(axis=1)
    best = scores[np.arange(scores.shape[0]), classes]
    wanted = best >= score_floor
    if labels is not None:
        wanted &= np.isin(classes, [COCO_LABELS.index(label) for label in labels])
    if not wanted.any():
        return []
    boxes = np.hstack([centres[wanted] - sizes[wanted] / 2.0, sizes[wanted]]) / ratio
    kept_scores, kept_classes = best[wanted], classes[wanted]
    keep = cv2.dnn.NMSBoxesBatched(boxes.tolist(), kept_scores.tolist(), kept_classes.tolist(), score_floor, NMS_IOU)
    detections: list[Detection] = []
    for index in np.asarray(keep, dtype=np.int64).reshape(-1):
        x, y, width, height = (float(value) for value in boxes[index])
        label = COCO_LABELS[int(kept_classes[index])]
        detections.append(Detection(label, round(float(kept_scores[index]), 3), (x, y, x + width, y + height)))
    return detections


class YoloxDetector:
    def __init__(
        self, model_path: Path, score_floor: float = 0.25, labels: frozenset[str] | None = frozenset({PHONE_LABEL})
    ) -> None:
        if not model_path.is_file():
            raise ModelMissingError(str(model_path))
        import onnxruntime as ort

        options = ort.SessionOptions()
        options.intra_op_num_threads = CPU_THREADS
        self._session: Any = ort.InferenceSession(
            str(model_path), sess_options=options, providers=["CPUExecutionProvider"]
        )
        model_input = self._session.get_inputs()[0]
        self._input_name: str = model_input.name
        self._size = int(model_input.shape[2])
        self._score_floor = score_floor
        self._labels = labels

    def detect(self, frame: Frame) -> list[Detection] | None:
        if frame.image is None:
            return None
        blob, ratio = letterbox(frame.image, self._size)
        raw = np.asarray(self._session.run(None, {self._input_name: blob})[0][0], dtype=np.float64)
        return decode(raw, ratio, self._size, self._score_floor, self._labels)

    def close(self) -> None:
        return None
