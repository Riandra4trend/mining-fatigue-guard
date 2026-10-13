"""Edge configuration that the central API versions and serves to every cab.

Defaults are starting points from the fatigue and alarm-management literature, not values validated on a site:
P80 PERCLOS over one minute, a 0.5 s eye closure as a microsleep, 2 s eyes off the road. Every value is bounded,
so a typo in the console cannot switch a detector off.
"""

from __future__ import annotations

from typing import Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

from .enums import SnapshotPolicy
from .site import SiteLayout

MIN_PHONE_RUNS = 4


class FatigueThresholds(BaseModel):
    model_config = ConfigDict(frozen=True)

    closed_fraction: float = Field(0.8, ge=0.5, le=0.95, description="Closure counted as eyes closed (P80)")
    reopen_fraction: float = Field(0.6, ge=0.3, le=0.9, description="Closure below which closed eyes reopen")
    reopen_frames: int = Field(2, ge=1, le=5, description="Open frames needed to end a closure")
    microsleep_s: float = Field(0.5, ge=0.3, le=3.0)
    slow_blink_s: float = Field(0.3, ge=0.15, le=1.0)
    slow_blink_window_s: float = Field(60.0, ge=20, le=600)
    slow_blink_caution_count: int = Field(4, ge=2, le=30)
    perclos_window_s: float = Field(60.0, ge=20, le=300)
    perclos_caution: float = Field(0.15, ge=0.05, le=0.6)
    perclos_clear: float = Field(0.10, ge=0.02, le=0.5)
    perclos_min_coverage: float = Field(0.5, ge=0.2, le=1.0)
    yawn_mar_delta: float = Field(0.35, ge=0.1, le=1.0, description="Mouth opening above the closed baseline")
    yawn_min_s: float = Field(1.5, ge=0.5, le=6.0)
    yawn_window_s: float = Field(600.0, ge=60, le=3600)
    yawn_caution_count: int = Field(3, ge=2, le=20)
    eyes_off_road_yaw_deg: float = Field(30.0, ge=10, le=80)
    eyes_off_road_pitch_deg: float = Field(22.0, ge=10, le=60)
    eyes_off_road_s: float = Field(2.0, ge=0.5, le=10.0)
    nod_pitch_deg: float = Field(15.0, ge=5, le=45)
    nod_drop_s: float = Field(0.8, ge=0.2, le=3.0)
    min_speed_kmh_for_distraction: float = Field(5.0, ge=0, le=30)
    face_missing_s: float = Field(5.0, ge=1, le=60)
    phone_detect_hz: float = Field(3.0, ge=1.0, le=15.0, description="How often the object detector runs")
    phone_min_score: float = Field(0.5, ge=0.2, le=0.95, description="Detector confidence counted as a phone")
    phone_window_s: float = Field(2.0, ge=0.5, le=10.0, description="Window a phone must be seen in")
    phone_min_share: float = Field(0.6, ge=0.3, le=1.0, description="Share of detector runs in the window")
    calibration_s: float = Field(30.0, ge=10, le=300)
    calibration_min_face_ratio: float = Field(0.6, ge=0.3, le=1.0)
    baseline_drift_ratio: float = Field(0.25, ge=0.05, le=1.0)

    @model_validator(mode="after")
    def _ordered(self) -> Self:
        if self.reopen_fraction >= self.closed_fraction:
            raise ValueError("reopen_fraction must be below closed_fraction")
        if self.slow_blink_s >= self.microsleep_s:
            raise ValueError("slow_blink_s must be below microsleep_s")
        if self.perclos_clear >= self.perclos_caution:
            raise ValueError("perclos_clear must be below perclos_caution")
        if self.phone_window_s * self.phone_detect_hz < MIN_PHONE_RUNS:
            raise ValueError("the phone window must hold at least four detector runs")
        return self


class AlarmTiming(BaseModel):
    model_config = ConfigDict(frozen=True)

    caution_enter_s: float = Field(1.0, ge=0, le=30)
    caution_clear_s: float = Field(15.0, ge=1, le=600)
    alarm_clear_s: float = Field(2.0, ge=0.5, le=60)
    alarm_min_s: float = Field(3.0, ge=0.5, le=60)
    episode_cooldown_s: float = Field(60.0, ge=0, le=1800)


class ComplianceThresholds(BaseModel):
    model_config = ConfigDict(frozen=True)

    default_speed_limit_kmh: float = Field(40.0, gt=0, le=80)
    overspeed_tolerance_kmh: float = Field(3.0, ge=0, le=20)
    overspeed_min_s: float = Field(3.0, ge=0.5, le=60)
    overspeed_clear_s: float = Field(3.0, ge=0.5, le=60)
    zone_buffer_m: float = Field(5.0, ge=0, le=50)
    max_position_accuracy_m: float = Field(15.0, ge=2, le=100)
    harsh_brake_g: float = Field(0.20, ge=0.05, le=1.0)
    harsh_accel_g: float = Field(0.20, ge=0.05, le=1.0)
    harsh_min_s: float = Field(0.4, ge=0.1, le=5.0)
    harsh_confirm_speed_change_kmh: float = Field(4.0, ge=0, le=30)
    harsh_cooldown_s: float = Field(10.0, ge=0, le=300)
    accel_filter_tau_s: float = Field(0.3, ge=0.05, le=3.0)
    stop_speed_kmh: float = Field(2.0, ge=0, le=10)
    moving_speed_kmh: float = Field(5.0, ge=1, le=20)
    no_stop_min_s: float = Field(20.0, ge=5, le=600)
    episode_cooldown_s: float = Field(60.0, ge=0, le=1800)


class EdgeConfig(BaseModel):
    model_config = ConfigDict(frozen=True)

    version: int = Field(ge=0, description="0 is the built-in default a cab uses before central answers")
    fatigue: FatigueThresholds = FatigueThresholds()
    alarm: AlarmTiming = AlarmTiming()
    compliance: ComplianceThresholds = ComplianceThresholds()
    snapshot_policy: SnapshotPolicy = SnapshotPolicy.OFF
    heartbeat_s: float = Field(10.0, ge=2, le=120)
    site: SiteLayout


class ThresholdsUpdate(BaseModel):
    """What a supervisor may change from the console; the site layout is managed separately."""

    model_config = ConfigDict(extra="forbid")

    fatigue: FatigueThresholds
    alarm: AlarmTiming
    compliance: ComplianceThresholds
    snapshot_policy: SnapshotPolicy
