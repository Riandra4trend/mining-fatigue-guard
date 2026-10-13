"""The synthetic object detector: returns the objects a synthetic frame carries.

The synthetic frame source already decides what a detector would have reported, misses and false positives included,
so the phone-use rule downstream sees imperfect detections exactly as it would from YOLOX on a real camera.
"""

from __future__ import annotations

from ..landmarks.types import Detection, Frame


class SyntheticObjectDetector:
    def detect(self, frame: Frame) -> list[Detection] | None:
        return list(frame.objects)

    def close(self) -> None:
        return None
