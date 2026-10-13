"""The long-running cab agent: the pipeline on the main thread, delivery on a worker thread.

The two threads share nothing but the SQLite outbox file (each with its own connection) and two single-value slots
(the latest heartbeat, a newly received configuration), so a stalled network can never hold up the frame loop or
the cab alarm.
"""

from __future__ import annotations

import json
import logging
import threading
import time
from collections.abc import Callable, Iterator
from datetime import UTC, datetime
from pathlib import Path

from guard_contracts.config import EdgeConfig
from guard_contracts.events import Heartbeat
from guard_contracts.site import SiteLayout
from guard_contracts.version import app_version

from ..compliance.rules import TelemetrySample
from ..delivery.uplink import Uplink
from ..landmarks.types import Frame
from .pipeline import EdgePipeline

log = logging.getLogger(__name__)

DELIVERY_TICK_S = 0.5
CONFIG_POLL_S = 60.0
PRUNE_DELIVERED_S = 24 * 3600.0
PRUNE_EVERY_S = 3600.0
UNCONFIGURED_SITE = SiteLayout(
    id="unconfigured", name="Unconfigured", origin_lat=0.0, origin_lon=0.0, bounds=((0.0, 0.0), (1.0, 1.0)), zones=[]
)


def default_config() -> EdgeConfig:
    return EdgeConfig(version=0, site=UNCONFIGURED_SITE)


def load_cached_config(path: Path) -> EdgeConfig:
    try:
        return EdgeConfig.model_validate_json(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default_config()


def save_cached_config(path: Path, config: EdgeConfig) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(config.model_dump(mode="json")), encoding="utf-8")
    temporary.replace(path)


class UplinkWorker:
    def __init__(
        self,
        uplink: Uplink,
        heartbeat: Callable[[], Heartbeat | None],
        heartbeat_s: float,
        config_version: Callable[[], int],
        on_config: Callable[[EdgeConfig], None],
    ) -> None:
        self._uplink = uplink
        self._heartbeat = heartbeat
        self._heartbeat_s = heartbeat_s
        self._config_version = config_version
        self._on_config = on_config
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._run, name="edge-uplink", daemon=True)

    def start(self) -> UplinkWorker:
        self._thread.start()
        return self

    def _run(self) -> None:
        next_heartbeat = next_config = next_prune = 0.0
        while not self._stop.wait(DELIVERY_TICK_S):
            now = time.monotonic()
            self._uplink.deliver_once()
            if now >= next_prune:
                self._uplink.prune_delivered(PRUNE_DELIVERED_S)
                next_prune = now + PRUNE_EVERY_S
            if now >= next_heartbeat:
                beat = self._heartbeat()
                if beat is not None:
                    self._uplink.send_heartbeat(beat)
                next_heartbeat = now + self._heartbeat_s
            if now >= next_config:
                config = self._uplink.fetch_config(self._config_version())
                if config is not None:
                    self._on_config(config)
                next_config = now + CONFIG_POLL_S

    def stop(self) -> None:
        self._stop.set()
        self._thread.join(timeout=5.0)


class EdgeAgent:
    def __init__(self, pipeline: EdgePipeline, config_cache: Path) -> None:
        self.pipeline = pipeline
        self._cache = config_cache
        self._started = time.monotonic()
        self._latest_heartbeat: Heartbeat | None = None
        self._pending_config: EdgeConfig | None = None
        self._stop = threading.Event()

    def latest_heartbeat(self) -> Heartbeat | None:
        return self._latest_heartbeat

    def offer_config(self, config: EdgeConfig) -> None:
        self._pending_config = config

    def stop(self) -> None:
        self._stop.set()

    def status(self) -> dict[str, object]:
        beat = self._latest_heartbeat
        return {
            "status": "ok",
            "service": "edge",
            "version": app_version(),
            "device_id": self.pipeline.identity.device_id,
            "state": self.pipeline.state.value,
            "calibration": self.pipeline.calibration_status.value,
            "outbox_depth": beat.outbox_depth if beat is not None else None,
            "config_version": self.pipeline.config.version,
            "uptime_s": round(time.monotonic() - self._started, 1),
        }

    def _apply_pending_config(self) -> None:
        config, self._pending_config = self._pending_config, None
        if config is None or config.version == self.pipeline.config.version:
            return
        self.pipeline.apply_config(config)
        save_cached_config(self._cache, config)

    def run(
        self,
        frames: Iterator[Frame],
        telemetry: Iterator[TelemetrySample] | None,
        pace: bool,
        on_frame: Callable[[Frame], None] | None = None,
    ) -> int:
        """Processes frames until the source ends or :meth:`stop` is called; returns the number of frames."""
        pending = next(telemetry, None) if telemetry is not None else None
        wall_start = time.monotonic()
        next_beat = 0.0
        count = 0
        for frame in frames:
            if self._stop.is_set():
                break
            while pending is not None and telemetry is not None and pending.t <= frame.t:
                self.pipeline.on_telemetry(pending)
                pending = next(telemetry, None)
            if pace:
                delay = wall_start + frame.t - time.monotonic()
                if delay > 0:
                    time.sleep(delay)
            self.pipeline.on_frame(frame)
            self._apply_pending_config()
            if frame.t >= next_beat:
                uptime = time.monotonic() - self._started
                self._latest_heartbeat = self.pipeline.heartbeat(datetime.now(UTC), uptime)
                next_beat = frame.t + self.pipeline.config.heartbeat_s
            if on_frame is not None:
                on_frame(frame)
            count += 1
        return count
