"""EAR, MAR and head pose against geometry whose answer is known exactly."""

from __future__ import annotations

import numpy as np
import pytest

from edge_agent.landmarks.face_model import Camera, FacePose, FaceRenderer, FaceShape, render_keypoints
from edge_agent.signals.head_pose import HeadPoseEstimator
from edge_agent.signals.ratios import combined_ear, eye_aspect_ratio, mouth_aspect_ratio


def eye(width: float, gap_outer: float, gap_inner: float) -> np.ndarray:
    return np.array(
        [
            (0, 0),
            (width / 3, -gap_outer / 2),
            (2 * width / 3, -gap_inner / 2),
            (width, 0),
            (2 * width / 3, gap_inner / 2),
            (width / 3, gap_outer / 2),
        ],
        dtype=np.float64,
    )


def test_ear_is_the_mean_lid_gap_over_the_eye_width() -> None:
    assert eye_aspect_ratio(eye(30.0, 9.0, 9.0)) == pytest.approx(0.3)
    assert eye_aspect_ratio(eye(30.0, 6.0, 12.0)) == pytest.approx((6 + 12) / (2 * 30))


def test_ear_does_not_depend_on_distance_to_the_camera() -> None:
    assert eye_aspect_ratio(eye(30.0, 9.0, 9.0) * 3.7) == pytest.approx(eye_aspect_ratio(eye(30.0, 9.0, 9.0)))


def test_ear_of_a_collapsed_eye_is_none_and_a_bad_shape_is_refused() -> None:
    assert eye_aspect_ratio(np.zeros((6, 2))) is None
    with pytest.raises(ValueError, match="six points"):
        eye_aspect_ratio(np.zeros((5, 2)))


def test_mar_is_the_mean_inner_lip_gap_over_the_mouth_width() -> None:
    mouth = np.array([(0, 0), (40, 0), (10, -5), (20, -6), (30, -5), (10, 5), (20, 6), (30, 5)], dtype=np.float64)
    assert mouth_aspect_ratio(mouth) == pytest.approx((10 + 12 + 10) / 3 / 40)


def test_combined_ear_trusts_the_wider_nearer_eye_more() -> None:
    near, far = eye(30.0, 9.0, 9.0), eye(10.0, 2.0, 2.0)
    assert combined_ear(near, far) == pytest.approx((0.3 * 30 + 0.2 * 10) / 40)


def test_open_and_closed_eyes_of_the_face_model_give_textbook_ear_values() -> None:
    open_eyes = render_keypoints(FaceShape(), FacePose(), Camera(), 1.0, 0.0)
    closed = render_keypoints(FaceShape(), FacePose(), Camera(), 0.0, 1.0)
    assert combined_ear(open_eyes.left_eye, open_eyes.right_eye) == pytest.approx(0.30, abs=0.01)
    assert combined_ear(closed.left_eye, closed.right_eye) == pytest.approx(0.067, abs=0.01)
    closed_mar, open_mar = mouth_aspect_ratio(closed.mouth), mouth_aspect_ratio(open_eyes.mouth)
    assert closed_mar is not None and open_mar is not None
    assert closed_mar > 0.85 and open_mar < 0.05


@pytest.mark.parametrize(("pitch", "yaw"), [(0, 0), (-20, 0), (15, 0), (0, 35), (0, -40), (-30, 25), (10, -15)])
def test_solve_pnp_recovers_a_known_head_pose(pitch: float, yaw: float) -> None:
    keypoints = render_keypoints(FaceShape(), FacePose(pitch=pitch, yaw=yaw), Camera(), 1.0, 0.0)
    pose = HeadPoseEstimator().estimate(keypoints.pose, keypoints.image_size)
    assert pose is not None
    assert pose.pitch == pytest.approx(pitch, abs=0.05)
    assert pose.yaw == pytest.approx(yaw, abs=0.05)


def test_head_pose_signs_follow_the_documented_convention() -> None:
    estimator = HeadPoseEstimator()
    down = render_keypoints(FaceShape(), FacePose(pitch=-20), Camera(), 1.0, 0.0)
    level = render_keypoints(FaceShape(), FacePose(), Camera(), 1.0, 0.0)
    eyes_to_nose = lambda kp: kp.pose[0, 1] - kp.pose[2:4, 1].mean()  # noqa: E731
    assert eyes_to_nose(down) > eyes_to_nose(level)
    estimate = estimator.estimate(down.pose, down.image_size)
    assert estimate is not None and estimate.pitch < 0


def test_head_pose_stays_within_a_few_degrees_under_landmark_noise() -> None:
    rng = np.random.default_rng(4)
    renderer = FaceRenderer(FaceShape(depth_factor=1.1), Camera())
    estimator = HeadPoseEstimator()
    errors = []
    for _ in range(200):
        pitch, yaw = rng.uniform(-30, 20), rng.uniform(-40, 40)
        keypoints = renderer.render(FacePose(pitch, yaw), 1.0, 0.0, rng.normal(0, 0.4, (26, 2)))
        pose = estimator.estimate(keypoints.pose, keypoints.image_size)
        assert pose is not None
        errors.append(max(abs(pose.pitch - pitch), abs(pose.yaw - yaw)))
    assert float(np.percentile(errors, 95)) < 5.0
