"""The in-cab pipeline: frames and telemetry in, cab alarm and outbox events out. No network on this path.

Per frame: landmarks, signals, calibration (only at the start of the shift), fatigue conditions, phone use (at the
detector's own rate), the alarm state machine, the cab output and, on a state change, an episode event. Per telemetry
sample: zones, driving rules and their episodes. The cab alarm is set before anything is queued, so the operator is
warned even if the disk is slow.
"""

from __future__ import annotations

import logging
from datetime import datetime

from guard_contracts.catalog import spec
from guard_contracts.config import EdgeConfig
from guard_contracts.enums import (
    LEVEL_STATE,
    AlarmLevel,
    CalibrationStatus,
    EventKind,
    EventType,
    OperatorState,
    Severity,
)
from guard_contracts.events import Heartbeat, Position, SignalTrace, Snapshot

from ..alarm.episodes import EpisodeEvent, EpisodeTracker
from ..alarm.output import AlarmOutput
from ..alarm.state_machine import AlarmStateMachine, Transition
from ..compliance.engine import ComplianceEngine, ComplianceResult
from ..compliance.rules import TelemetrySample
from ..delivery.outbox import Outbox
from ..fatigue.calibration import OperatorBaseline
from ..fatigue.monitor import FatigueMonitor, FatigueTick
from ..landmarks.types import FaceKeypoints, Frame, LandmarkProvider, ObjectDetector
from ..objects.phone import PhoneState
from ..privacy import make_snapshot
from ..signals.extractor import SignalExtractor
from ..storage.baselines import BaselineStore
from ..trace import TraceBuffer
from .calibration_step import CalibrationStep
from .distraction import PhoneStep
from .events import EventContext, EventFactory, Identity
from .heartbeat import HeartbeatInputs, build_heartbeat
from .peaks import EpisodePeaks

log = logging.getLogger(__name__)


class EdgePipeline:
    def __init__(
        self,
        identity: Identity,
        config: EdgeConfig,
        provider: LandmarkProvider,
        outbox: Outbox,
        baselines: BaselineStore,
        alarm: AlarmOutput,
        events: EventFactory,
        detector: ObjectDetector | None = None,
    ) -> None:
        self.identity = identity
        self.config = config
        self.outbox = outbox
        self._provider = provider
        self._alarm = alarm
        self._events = events
        self._extractor = SignalExtractor()
        self._calibration = CalibrationStep(identity, config.fatigue, baselines, events)
        self._monitor = FatigueMonitor(config.fatigue, self._calibration.baseline)
        self._phone = PhoneStep(detector, config.fatigue)
        self._machine = AlarmStateMachine(config.alarm)
        self._episodes = EpisodeTracker(config.alarm.episode_cooldown_s, events.episode_id)
        self._compliance = ComplianceEngine(config.site, config.compliance, events.episode_id)
        self._trace = TraceBuffer()
        self._peaks = EpisodePeaks()
        self._alarm_kinds: set[EventKind] = set()
        self._position: Position | None = None
        self._zone_id: str | None = None
        self._speed: float | None = None
        self.last_tick: FatigueTick | None = None
        self.last_keypoints: FaceKeypoints | None = None
        self.last_conditions: list[EventKind] = []

    @property
    def level(self) -> AlarmLevel:
        return self._machine.level

    @property
    def state(self) -> OperatorState:
        if self._machine.level > AlarmLevel.NORMAL:
            return LEVEL_STATE[self._machine.level]
        return OperatorState.CALIBRATING if self._calibration.running else OperatorState.NORMAL

    def on_frame(self, frame: Frame) -> FatigueTick:
        keypoints = self._provider.detect(frame)
        signals = self._extractor.extract(frame.t, keypoints)
        baseline = self._calibration.step(signals, self._context())
        if baseline is not None:
            self._monitor.set_baseline(baseline)
        tick = self._monitor.update(signals, self._speed)
        phone = self._phone.step(frame, keypoints, self._speed)
        conditions = [*tick.conditions, *self._phone.conditions]
        self._trace.add(frame.t, tick.closure, tick.pitch_rel, tick.yaw_rel)
        transition = self._machine.update(frame.t, conditions)
        self._alarm.set_level(self._machine.level)
        if transition is not None:
            log.info("cab state changed", extra=transition.log_fields())
        episode = self._track_episode(frame.t, conditions, transition, tick, phone)
        self.last_tick, self.last_keypoints, self.last_conditions = tick, keypoints, conditions
        if episode is not None:
            self._emit_fatigue(episode, tick, phone, frame, keypoints)
        return tick

    def _track_episode(
        self,
        t: float,
        conditions: list[EventKind],
        transition: Transition | None,
        tick: FatigueTick,
        phone: PhoneState,
    ) -> EpisodeEvent | None:
        """One episode per spell away from NORMAL; a fresh alarm-level condition counts as another occurrence."""
        alarm_kinds = {kind for kind in conditions if spec(kind).cab_level == AlarmLevel.ALARM}
        rising = bool(alarm_kinds - self._alarm_kinds)
        self._alarm_kinds = alarm_kinds
        if self._machine.level == AlarmLevel.NORMAL:
            return None if transition is None else self._episodes.clear(t)
        self._peaks.update(tick, phone)
        causes = conditions or (list(transition.causes) if transition is not None else [])
        episode = self._episodes.activate(t, causes, retrigger=rising)
        if episode is not None and episode.type == EventType.EPISODE_OPENED:
            self._peaks.reset()
            self._peaks.update(tick, phone)
        return episode

    def _emit_fatigue(
        self,
        episode: EpisodeEvent,
        tick: FatigueTick,
        phone: PhoneState,
        frame: Frame,
        keypoints: FaceKeypoints | None,
    ) -> None:
        snapshot = None
        if spec(episode.kind).severity == Severity.CRITICAL and episode.type == EventType.EPISODE_OPENED:
            snapshot = make_snapshot(frame.image, keypoints, self.config.snapshot_policy)
        phone_metrics = phone.metrics() if EventKind.PHONE_USE in episode.causes else {}
        metrics = {**tick.metrics(), **phone_metrics, **self._peaks.values}
        self._events.episode(episode, self._context(metrics, self._trace.snapshot(frame.t), snapshot))

    def _context(
        self,
        metrics: dict[str, float] | None = None,
        trace: SignalTrace | None = None,
        snapshot: Snapshot | None = None,
    ) -> EventContext:
        return EventContext(self._position, self._zone_id, metrics, trace, snapshot)

    def on_telemetry(self, sample: TelemetrySample) -> ComplianceResult:
        result = self._compliance.update(sample)
        self._speed = sample.speed_kmh
        self._zone_id = result.zones.primary_zone_id
        self._position = sample.position(result.point)
        for episode, metrics in result.episodes:
            self._events.episode(episode, self._context(metrics))
        for record in result.records:
            self._events.record(record.t, record.kind, self._context(record.metrics))
        return result

    def apply_config(self, config: EdgeConfig) -> None:
        """Thresholds change live without losing what the detectors have seen; the baseline stays frozen."""
        self.config = config
        self._machine.set_timing(config.alarm)
        self._episodes.set_cooldown(config.alarm.episode_cooldown_s)
        self._compliance.reconfigure(config.site, config.compliance)
        self._calibration.set_thresholds(config.fatigue)
        self._monitor.set_thresholds(config.fatigue)
        self._phone.set_thresholds(config.fatigue)
        log.info("configuration applied", extra={"config_version": config.version})

    def heartbeat(self, sent_at: datetime, uptime_s: float) -> Heartbeat:
        inputs = HeartbeatInputs(self.state, self._calibration.status, self._position, self._zone_id, uptime_s)
        return build_heartbeat(self.identity, self.config, self.outbox, self.last_tick, inputs, sent_at)

    @property
    def calibration_status(self) -> CalibrationStatus:
        return self._calibration.status

    @property
    def baseline(self) -> OperatorBaseline:
        return self._monitor.baseline

    @property
    def phone_detection(self) -> bool:
        return self._phone.enabled

    @property
    def position(self) -> Position | None:
        return self._position

    @property
    def zone_id(self) -> str | None:
        return self._zone_id
