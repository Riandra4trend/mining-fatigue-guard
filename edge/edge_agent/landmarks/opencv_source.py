"""Frame sources with real pixels: a webcam (device index) or a video file, both through OpenCV."""

from __future__ import annotations

import time
from collections.abc import Iterator

import cv2
import numpy as np

from .types import Frame

MAX_WIDTH = 640
DEFAULT_FPS = 15.0


class FrameSourceError(RuntimeError):
    pass


class OpenCVFrameSource:
    """A file is timed by its frame rate; a webcam by the monotonic clock, since its rate drifts with exposure."""

    def __init__(self, source: int | str, fps_hint: float = DEFAULT_FPS) -> None:
        self._capture = cv2.VideoCapture(source)
        if not self._capture.isOpened():
            raise FrameSourceError(f"cannot open frame source {source!r}")
        reported = float(self._capture.get(cv2.CAP_PROP_FPS) or 0.0)
        self.fps = reported if reported > 0 else fps_hint
        self._is_file = isinstance(source, str)

    def frames(self) -> Iterator[Frame]:
        start = time.monotonic()
        index = 0
        while True:
            ok, image = self._capture.read()
            if not ok:
                return
            height, width = image.shape[:2]
            if width > MAX_WIDTH:
                image = cv2.resize(image, (MAX_WIDTH, round(height * MAX_WIDTH / width)), interpolation=cv2.INTER_AREA)
            t = index / self.fps if self._is_file else time.monotonic() - start
            index += 1
            yield Frame(t=t, image=np.asarray(image, dtype=np.uint8))

    def close(self) -> None:
        self._capture.release()
