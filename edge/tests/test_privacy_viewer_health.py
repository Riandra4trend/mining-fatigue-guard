"""Snapshot privacy, the debug viewer rendering and the cab health endpoint."""

from __future__ import annotations

import base64
import json
import urllib.request

import cv2
import numpy as np

from edge_agent.landmarks.face_model import Camera, FacePose, FaceShape, render_keypoints
from edge_agent.privacy import make_snapshot
from edge_agent.runtime.health import HealthServer
from edge_agent.viewer import CRITICAL, HEIGHT, WIDTH, ViewState, render_view
from guard_contracts.enums import EventKind, OperatorState, SnapshotPolicy


def textured_frame() -> np.ndarray:
    rng = np.random.default_rng(3)
    return rng.integers(0, 255, (480, 640, 3), dtype=np.uint8)


def decode(jpeg_base64: str) -> np.ndarray:
    data = np.frombuffer(base64.b64decode(jpeg_base64), dtype=np.uint8)
    image = cv2.imdecode(data, cv2.IMREAD_COLOR)
    assert image is not None
    return image


def face_detail(image: np.ndarray, box: tuple[int, int, int, int]) -> float:
    x0, y0, x1, y1 = box
    return float(cv2.Laplacian(cv2.cvtColor(image[y0:y1, x0:x1], cv2.COLOR_BGR2GRAY), cv2.CV_64F).var())


def test_policy_off_sends_no_image_at_all() -> None:
    keypoints = render_keypoints(FaceShape(), FacePose(), Camera(), 1.0, 0.0)
    assert make_snapshot(textured_frame(), keypoints, SnapshotPolicy.OFF) is None


def test_blurred_snapshot_is_downscaled_and_the_face_loses_its_detail() -> None:
    keypoints = render_keypoints(FaceShape(), FacePose(), Camera(), 1.0, 0.0)
    blurred = make_snapshot(textured_frame(), keypoints, SnapshotPolicy.BLURRED)
    evidence = make_snapshot(textured_frame(), keypoints, SnapshotPolicy.EVIDENCE)
    assert blurred is not None and evidence is not None
    assert (blurred.width, blurred.height) == (320, 240) and blurred.blurred and not evidence.blurred
    face = (150, 110, 170, 130)
    assert face_detail(decode(blurred.jpeg_base64), face) < 0.05 * face_detail(decode(evidence.jpeg_base64), face)


def test_without_a_located_face_the_whole_snapshot_is_blurred() -> None:
    snapshot = make_snapshot(textured_frame(), None, SnapshotPolicy.BLURRED)
    assert snapshot is not None
    image = decode(snapshot.jpeg_base64)
    assert face_detail(image, (0, 0, 320, 240)) < 50.0


def test_viewer_marks_an_alarm_with_shape_colour_and_text_on_the_frame() -> None:
    keypoints = render_keypoints(FaceShape(), FacePose(), Camera(), 0.0, 0.0)
    view = ViewState(
        state=OperatorState.ALARM,
        source_label="synthetic",
        title="HT-101",
        image=None,
        keypoints=keypoints,
        ear=0.07,
        open_ear=0.3,
        closure=1.0,
        perclos=0.04,
        blinks_per_min=14,
        slow_blinks=0,
        yawns=0,
        pitch_rel=-16.0,
        yaw_rel=-1.0,
        speed_kmh=28.0,
        zone="Ramp R1",
        outbox_depth=2,
        conditions=(EventKind.MICROSLEEP,),
        closure_trace=(0.0, 0.1, 1.0, 1.0),
    )
    image = render_view(view)
    assert image.shape == (HEIGHT, WIDTH, 3)
    assert tuple(int(v) for v in image[3, WIDTH // 2]) == CRITICAL


def test_health_endpoint_reports_status_and_version_and_nothing_else_is_served() -> None:
    server = HealthServer(0, lambda: {"status": "ok", "service": "edge", "version": "0.1.0"}).start()
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{server.port}/health", timeout=5) as response:
            body = json.loads(response.read())
        assert body == {"status": "ok", "service": "edge", "version": "0.1.0"}
        try:
            urllib.request.urlopen(f"http://127.0.0.1:{server.port}/secrets", timeout=5)
        except urllib.error.HTTPError as error:
            assert error.code == 404
        else:
            raise AssertionError("expected 404")
    finally:
        server.stop()
