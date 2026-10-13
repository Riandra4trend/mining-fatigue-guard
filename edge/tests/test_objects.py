"""Phone use: YOLOX output decoding on a hand-built tensor, the model wiring, and the rule on imperfect detections."""

from __future__ import annotations

import math
from pathlib import Path

import numpy as np
import pytest

from edge_agent.landmarks.types import Detection, Frame
from edge_agent.model_files import ModelMissingError
from edge_agent.objects.coco import COCO_LABELS, PHONE_LABEL
from edge_agent.objects.phone import PhoneUseMonitor, operator_region, phone_score
from edge_agent.objects.yolox import PAD_VALUE, YoloxDetector, anchor_grid, decode, letterbox
from guard_contracts.config import FatigueThresholds

SIZE = 416
ANCHORS = (SIZE // 8) ** 2 + (SIZE // 16) ** 2 + (SIZE // 32) ** 2
MODEL = Path(__file__).resolve().parents[2] / "models" / "yolox_nano.onnx"
FACE = (270.0, 170.0, 370.0, 300.0)
FPS = 15.0


def raw_with(entries: list[tuple[int, tuple[float, float, float, float], float, int, float]]) -> np.ndarray:
    """An all-quiet model output with chosen anchors set: (anchor, (dx, dy, log w, log h), objectness, class, score)."""
    raw = np.zeros((ANCHORS, 85))
    for anchor, box, objectness, label, score in entries:
        raw[anchor, :4] = box
        raw[anchor, 4] = objectness
        raw[anchor, 5 + label] = score
    return raw


def test_the_phone_class_is_where_coco_detectors_put_it() -> None:
    assert len(COCO_LABELS) == 80 and COCO_LABELS.index(PHONE_LABEL) == 67


def test_anchors_follow_the_three_strides_in_model_order() -> None:
    cells, strides = anchor_grid(SIZE)
    assert cells.shape == (ANCHORS, 2) == (3549, 2)
    assert strides[0, 0] == 8 and strides[2704, 0] == 16 and strides[-1, 0] == 32
    assert tuple(cells[53]) == (1.0, 1.0)


def test_letterbox_keeps_the_aspect_ratio_and_pads_grey() -> None:
    blob, ratio = letterbox(np.zeros((480, 640, 3), dtype=np.uint8), SIZE)
    assert blob.shape == (1, 3, SIZE, SIZE) and ratio == pytest.approx(0.65)
    assert blob[0, :, -1, 0].tolist() == [PAD_VALUE] * 3 and blob[0, 0, 0, 0] == 0.0


def test_decode_places_the_box_in_image_pixels_and_suppresses_duplicates() -> None:
    anchor = 20 * 52 + 10
    raw = raw_with(
        [
            (anchor, (0.5, 0.5, math.log(4), math.log(6)), 0.9, 67, 0.8),
            (anchor + 1, (-0.4, 0.5, math.log(4), math.log(6)), 0.9, 67, 0.5),
            (anchor + 30, (0.5, 0.5, math.log(8), math.log(8)), 0.95, 0, 0.9),
        ]
    )
    phones = decode(raw, 0.65, SIZE, 0.25, frozenset({PHONE_LABEL}))
    assert len(phones) == 1
    phone = phones[0]
    assert phone.label == PHONE_LABEL and phone.score == pytest.approx(0.72)
    x0, y0, x1, y1 = phone.box
    assert ((x0 + x1) / 2, (y0 + y1) / 2) == pytest.approx((84 / 0.65, 164 / 0.65))
    assert (x1 - x0, y1 - y0) == pytest.approx((32 / 0.65, 48 / 0.65))
    everything = decode(raw, 0.65, SIZE, 0.25, None)
    assert sorted(detection.label for detection in everything) == ["cell phone", "person"]


def test_decode_ignores_weak_scores_and_refuses_a_mismatched_output() -> None:
    assert decode(raw_with([(5, (0.0, 0.0, 0.0, 0.0), 0.4, 67, 0.5)]), 1.0, SIZE, 0.25, None) == []
    with pytest.raises(ValueError, match="input size"):
        decode(np.zeros((10, 85)), 1.0, SIZE, 0.25, None)


def test_a_missing_detector_model_is_reported_clearly(tmp_path: Path) -> None:
    with pytest.raises(ModelMissingError):
        YoloxDetector(tmp_path / "absent.onnx")


@pytest.mark.skipif(not MODEL.is_file(), reason="run `npm run models` to download YOLOX-Nano")
def test_the_real_model_runs_and_finds_no_phone_in_an_empty_cab() -> None:
    pytest.importorskip("onnxruntime")
    detector = YoloxDetector(MODEL)
    try:
        assert detector.detect(Frame(t=0.0, image=np.full((480, 640, 3), 40, dtype=np.uint8))) == []
        assert detector.detect(Frame(t=0.1)) is None
    finally:
        detector.close()


def phone(score: float = 0.8, box: tuple[float, float, float, float] = (380.0, 300.0, 425.0, 400.0)) -> Detection:
    return Detection(PHONE_LABEL, score, box)


def run_monitor(
    seen: list[bool], moving: bool = True, detection: Detection | None = None
) -> list[tuple[float, bool, float | None]]:
    """Feeds a detector run on every fifth frame (3 Hz at 15 fps) and returns (t, active, share) per frame."""
    monitor = PhoneUseMonitor(FatigueThresholds())
    states = []
    for index, holding in enumerate(seen):
        t = index / FPS
        detections = None if index % 5 else ([detection or phone()] if holding else [])
        state = monitor.update(t, detections, FACE, moving)
        states.append((t, state.active, state.share))
    return states


def test_a_phone_held_near_the_operator_while_driving_raises_phone_use() -> None:
    states = run_monitor([False] * 30 + [True] * 60)
    first = next(t for t, active, _ in states if active)
    assert 2.0 + 0.3 <= first <= 2.0 + 1.5
    assert states[-1][2] == pytest.approx(1.0)


def test_a_glance_at_a_phone_or_a_phone_while_parked_raises_nothing() -> None:
    assert not any(active for _, active, _ in run_monitor([False] * 30 + [True] * 8 + [False] * 40))
    assert not any(active for _, active, _ in run_monitor([True] * 90, moving=False))


def test_a_phone_far_from_the_operator_is_not_phone_use() -> None:
    mounted = phone(box=(10.0, 10.0, 40.0, 60.0))
    assert phone_score([mounted], FACE, 0.5) == 0.0
    assert phone_score([mounted], None, 0.5) == 0.8
    region = operator_region(FACE)
    assert region[0] < FACE[0] and region[3] > FACE[3] + 2 * (FACE[3] - FACE[1])
    assert not any(active for _, active, _ in run_monitor([True] * 90, detection=mounted))


def test_missed_detections_after_the_alarm_do_not_end_it_at_once() -> None:
    held = [True] * 60
    flicker = [index % 15 < 5 for index in range(45)]
    states = run_monitor(held + flicker)
    assert all(active for t, active, _ in states if 4.0 < t < 5.0)


def test_scattered_false_detections_never_add_up_to_phone_use() -> None:
    every_tenth_run = [index % 50 == 0 for index in range(int(FPS * 120))]
    assert not any(active for _, active, _ in run_monitor(every_tenth_run))
