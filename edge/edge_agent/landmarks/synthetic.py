"""The synthetic landmark stream: a frame source whose frames carry keypoints instead of pixels.

It drives the whole pipeline without a camera, a face or a GPU: behaviour on a timeline, rendered through a face
model seen from the operator's camera angle, with landmark noise and the occasional dropped detection. Each frame also
carries what an object detector would have reported: a phone in the operator's hand while they use one (missed now
and then), and a rare false phone elsewhere, so the phone-use rule is exercised on imperfect detections.
"""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass, field

import numpy as np

from ..objects.coco import PHONE_LABEL
from .behaviour import Behaviour, FaceState
from .face_model import Camera, FacePose, FaceRenderer, FaceShape
from .types import Box, Detection, FaceKeypoints, Frame

FACE_POINTS = 26
OBJECT_SEED_OFFSET = 7919
PHONE_SCORE = (0.55, 0.93)
FALSE_PHONE_SCORE = (0.5, 0.62)
PHONE_OFFSET = (0.1, 0.9)
PHONE_SIZE = (0.45, 0.75)


@dataclass(frozen=True, slots=True)
class OperatorFace:
    """How one operator looks to their cab camera: face shape, mounting angle, landmark and detector noise."""

    shape: FaceShape = field(default_factory=FaceShape)
    camera: Camera = field(default_factory=Camera)
    pitch_offset: float = 0.0
    yaw_offset: float = 0.0
    noise_px: float = 0.4
    dropout: float = 0.003
    phone_miss: float = 0.2
    false_phone: float = 0.002


def phone_box(face: Box, jitter: tuple[float, float]) -> Box:
    """A phone held in the right hand, just below and beside the chin, sized relative to the face."""
    x0, y0, x1, y1 = face
    width, height = x1 - x0, y1 - y0
    cx = x1 + (PHONE_OFFSET[0] + jitter[0]) * width
    cy = y1 + (PHONE_OFFSET[1] + jitter[1]) * height
    half_w, half_h = PHONE_SIZE[0] * width / 2.0, PHONE_SIZE[1] * height / 2.0
    return (cx - half_w, cy - half_h, cx + half_w, cy + half_h)


class SyntheticFrameSource:
    def __init__(
        self,
        behaviour: Behaviour,
        face: OperatorFace,
        fps: float,
        duration_s: float,
        seed: int,
        start_t: float = 0.0,
    ) -> None:
        self.fps = fps
        self._behaviour = behaviour
        self._face = face
        self._renderer = FaceRenderer(face.shape, face.camera)
        self._duration = duration_s
        self._start = start_t
        self._rng = np.random.default_rng(seed)
        self._object_rng = np.random.default_rng(seed + OBJECT_SEED_OFFSET)

    def _keypoints(self, state: FaceState) -> FaceKeypoints | None:
        if not state.visible or float(self._rng.random()) < self._face.dropout:
            return None
        pose = FacePose(pitch=state.pitch + self._face.pitch_offset, yaw=state.yaw + self._face.yaw_offset)
        noise = self._rng.normal(0.0, self._face.noise_px, (FACE_POINTS, 2)) if self._face.noise_px > 0 else None
        return self._renderer.render(pose, state.eye_openness, state.mouth_open, noise)

    def _objects(self, state: FaceState, keypoints: FaceKeypoints | None) -> tuple[Detection, ...]:
        if keypoints is None:
            return ()
        rng = self._object_rng
        holding = state.phone and float(rng.random()) >= self._face.phone_miss
        false_alarm = not state.phone and float(rng.random()) < self._face.false_phone
        if not (holding or false_alarm):
            return ()
        score = float(rng.uniform(*(PHONE_SCORE if holding else FALSE_PHONE_SCORE)))
        jitter = (float(rng.normal(0.0, 0.05)), float(rng.normal(0.0, 0.05)))
        return (Detection(PHONE_LABEL, round(score, 3), phone_box(keypoints.bounding_box(), jitter)),)

    def frame_at(self, t: float) -> Frame:
        state = self._behaviour.state_at(t)
        keypoints = self._keypoints(state)
        return Frame(t=t, synthetic=keypoints, objects=self._objects(state, keypoints))

    def keypoints_at(self, t: float) -> FaceKeypoints | None:
        return self.frame_at(t).synthetic

    def frames(self) -> Iterator[Frame]:
        count = int(self._duration * self.fps)
        for index in range(count):
            yield self.frame_at(self._start + index / self.fps)

    def close(self) -> None:
        return None


class SyntheticLandmarkProvider:
    """Returns the keypoints the synthetic frame carries; ``None`` stands for "no face detected"."""

    def detect(self, frame: Frame) -> FaceKeypoints | None:
        return frame.synthetic

    def close(self) -> None:
        return None
