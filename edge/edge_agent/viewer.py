"""A small debug viewer for the bench: the camera view with landmarks, the live signals and the cab state.

Colours are the control-room tokens (``dashboard/src/styles/tokens.css``) in OpenCV's BGR order, and the state is
always shape plus colour plus text. Rendering is a pure function of a :class:`ViewState`, so it is tested without a
window; ``show`` opens one only when OpenCV has a GUI.
"""

from __future__ import annotations

from dataclasses import dataclass

import cv2
import numpy as np
from numpy.typing import NDArray

from guard_contracts.enums import EventKind, OperatorState

from . import messages as copy
from .landmarks.types import Detection, FaceKeypoints, ImageArray

WIDTH, HEIGHT, CAMERA_W, CAMERA_H, TOP = 960, 600, 640, 480, 56
BACKGROUND, SURFACE, BORDER = (23, 17, 11), (34, 26, 17), (60, 48, 34)
TEXT, MUTED = (243, 237, 230), (171, 155, 139)
CRITICAL, WARNING, NORMAL, INFO = (79, 77, 255), (32, 176, 255), (113, 204, 46), (238, 211, 34)
STATE_COLOUR = {
    OperatorState.ALARM: CRITICAL,
    OperatorState.CAUTION: WARNING,
    OperatorState.NORMAL: NORMAL,
    OperatorState.CALIBRATING: INFO,
}
FONT = cv2.FONT_HERSHEY_SIMPLEX
TRACE_POINTS = 150


@dataclass(frozen=True, slots=True)
class ViewState:
    state: OperatorState
    source_label: str
    title: str
    image: ImageArray | None
    keypoints: FaceKeypoints | None
    ear: float | None
    open_ear: float
    closure: float | None
    perclos: float | None
    blinks_per_min: float
    slow_blinks: int
    yawns: int
    pitch_rel: float | None
    yaw_rel: float | None
    speed_kmh: float | None
    zone: str | None
    outbox_depth: int
    conditions: tuple[EventKind, ...]
    closure_trace: tuple[float | None, ...]
    objects: tuple[Detection, ...] = ()


def _text(
    canvas: ImageArray,
    text: str,
    at: tuple[int, int],
    scale: float = 0.5,
    colour: tuple[int, int, int] = TEXT,
    thickness: int = 1,
) -> None:
    cv2.putText(canvas, text, at, FONT, scale, colour, thickness, cv2.LINE_AA)


def _badge(canvas: ImageArray, state: OperatorState, x: int, y: int) -> None:
    colour = STATE_COLOUR[state]
    if state == OperatorState.ALARM:
        shape = np.array([(x, y - 11), (x + 11, y), (x, y + 11), (x - 11, y)], dtype=np.int32)
    elif state == OperatorState.CAUTION:
        shape = np.array([(x, y - 11), (x + 12, y + 9), (x - 12, y + 9)], dtype=np.int32)
    else:
        cv2.circle(canvas, (x, y), 9, colour, -1, cv2.LINE_AA)
        shape = None
    if shape is not None:
        cv2.fillPoly(canvas, [shape], colour, cv2.LINE_AA)
    _text(canvas, copy.STATE_LABEL[state], (x + 20, y + 7), 0.7, colour, 2)


def _camera(view: ViewState) -> ImageArray:
    if view.image is not None:
        return np.asarray(cv2.resize(view.image, (CAMERA_W, CAMERA_H)), dtype=np.uint8)
    canvas = np.full((CAMERA_H, CAMERA_W, 3), SURFACE, dtype=np.uint8)
    for x in range(0, CAMERA_W, 40):
        cv2.line(canvas, (x, 0), (x, CAMERA_H), BACKGROUND, 1)
    for y in range(0, CAMERA_H, 40):
        cv2.line(canvas, (0, y), (CAMERA_W, y), BACKGROUND, 1)
    return canvas


def _scale(keypoints: FaceKeypoints) -> NDArray[np.float64]:
    """From the camera's pixels to the 640 x 480 panel, whatever resolution the camera delivers."""
    width, height = keypoints.image_size
    return np.array([CAMERA_W / width, CAMERA_H / height], dtype=np.float64)


def _landmarks(canvas: ImageArray, keypoints: FaceKeypoints | None) -> None:
    if keypoints is None:
        _text(canvas, copy.NO_FACE, (CAMERA_W // 2 - 90, CAMERA_H // 2), 0.7, WARNING, 2)
        return
    scale = _scale(keypoints)
    for group in (keypoints.left_eye, keypoints.right_eye):
        cv2.polylines(canvas, [(group * scale).astype(np.int32)], True, INFO, 1, cv2.LINE_AA)
    mouth = keypoints.mouth * scale
    outline = np.vstack([mouth[0], mouth[2:5], mouth[1], mouth[5:8][::-1]]).astype(np.int32)
    cv2.polylines(canvas, [outline], True, INFO, 1, cv2.LINE_AA)
    for point in keypoints.pose * scale:
        cv2.circle(canvas, (int(point[0]), int(point[1])), 3, MUTED, -1, cv2.LINE_AA)
    x0, y0, x1, y1 = (int(value) for value in np.array(keypoints.bounding_box()) * np.tile(scale, 2))
    cv2.rectangle(canvas, (x0 - 30, y0 - 50), (x1 + 30, y1 + 30), BORDER, 1)


def _objects(canvas: ImageArray, objects: tuple[Detection, ...], keypoints: FaceKeypoints | None) -> None:
    """Detected phones in amber with their confidence: shape (a box), colour and text together."""
    scale = np.ones(2) if keypoints is None else _scale(keypoints)
    for detection in objects:
        x0, y0, x1, y1 = (int(value) for value in np.array(detection.box) * np.tile(scale, 2))
        cv2.rectangle(canvas, (x0, y0), (x1, y1), WARNING, 2)
        _text(canvas, f"{copy.PHONE} {detection.score:.2f}", (x0, max(14, y0 - 6)), 0.5, WARNING, 1)


def _fmt(value: float | None, pattern: str) -> str:
    return copy.NOT_AVAILABLE if value is None else pattern.format(value)


def _panel(canvas: ImageArray, view: ViewState) -> None:
    x, y = CAMERA_W + 24, TOP + 32
    rows = [
        (copy.METRIC_EAR, f"{_fmt(view.ear, '{:.3f}')}  ({copy.METRIC_BASELINE} {view.open_ear:.3f})"),
        (copy.METRIC_PERCLOS, _fmt(None if view.perclos is None else view.perclos * 100, "{:.1f} %")),
        (copy.METRIC_BLINKS, f"{view.blinks_per_min:.0f}"),
        (copy.METRIC_SLOW_BLINKS, str(view.slow_blinks)),
        (copy.METRIC_YAWNS, str(view.yawns)),
        (copy.METRIC_HEAD, f"{_fmt(view.pitch_rel, '{:+.0f}')} / {_fmt(view.yaw_rel, '{:+.0f}')} {copy.UNIT_DEG}"),
        (copy.METRIC_SPEED, f"{_fmt(view.speed_kmh, '{:.0f}')} {copy.UNIT_KMH}"),
        (copy.METRIC_ZONE, view.zone or copy.OUTSIDE_ZONES),
        (copy.METRIC_OUTBOX, str(view.outbox_depth)),
    ]
    closure = view.closure or 0.0
    _text(canvas, copy.METRIC_CLOSURE, (x, y), 0.45, MUTED)
    cv2.rectangle(canvas, (x, y + 10), (x + 270, y + 24), BORDER, -1)
    cv2.rectangle(canvas, (x, y + 10), (x + int(270 * closure), y + 24), CRITICAL if closure >= 0.8 else INFO, -1)
    cv2.line(canvas, (x + 216, y + 6), (x + 216, y + 28), TEXT, 1)
    y += 52
    for label, value in rows:
        _text(canvas, label, (x, y), 0.45, MUTED)
        _text(canvas, value, (x, y + 20), 0.55, TEXT)
        y += 44
    _text(canvas, copy.ACTIVE_CONDITIONS, (x, y), 0.45, MUTED)
    labels = [copy.KIND_LABEL[kind] for kind in view.conditions] or [copy.NONE_ACTIVE]
    for index, label in enumerate(labels[:3]):
        colour = CRITICAL if view.conditions else TEXT
        _text(canvas, label, (x, y + 22 + index * 22), 0.55, colour)


def _trace(canvas: ImageArray, values: tuple[float | None, ...]) -> None:
    x0, y0, width, height = 16, TOP + CAMERA_H + 22, CAMERA_W - 32, 34
    _text(canvas, copy.CLOSURE_TRACE, (x0, y0 - 6), 0.4, MUTED)
    cv2.rectangle(canvas, (x0, y0), (x0 + width, y0 + height), BORDER, 1)
    threshold_y = y0 + int(height * 0.2)
    cv2.line(canvas, (x0, threshold_y), (x0 + width, threshold_y), WARNING, 1)
    points = [
        (x0 + int(i * width / max(1, TRACE_POINTS - 1)), y0 + int(height * (1.0 - v)))
        for i, v in enumerate(values[-TRACE_POINTS:])
        if v is not None
    ]
    if len(points) > 1:
        cv2.polylines(canvas, [np.array(points, dtype=np.int32)], False, INFO, 1, cv2.LINE_AA)


def render_view(view: ViewState) -> ImageArray:
    canvas = np.full((HEIGHT, WIDTH, 3), BACKGROUND, dtype=np.uint8)
    camera = _camera(view)
    _landmarks(camera, view.keypoints)
    _objects(camera, view.objects, view.keypoints)
    canvas[TOP : TOP + CAMERA_H, 0:CAMERA_W] = camera
    _text(canvas, view.title, (16, 34), 0.6, TEXT, 1)
    _text(canvas, view.source_label, (16, TOP + CAMERA_H - 12), 0.45, MUTED)
    _badge(canvas, view.state, CAMERA_W + 34, 30)
    _panel(canvas, view)
    _trace(canvas, view.closure_trace)
    if view.state == OperatorState.ALARM:
        cv2.rectangle(canvas, (2, 2), (WIDTH - 3, HEIGHT - 3), CRITICAL, 4)
    return canvas


def show(image: ImageArray) -> bool:
    """Shows a frame in a window; returns ``False`` when the user closes it with Esc or Q."""
    cv2.imshow(copy.VIEWER_TITLE, image)
    return cv2.waitKey(1) & 0xFF not in (27, ord("q"))
