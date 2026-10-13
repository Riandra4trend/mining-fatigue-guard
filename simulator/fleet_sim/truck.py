"""One simulated cab: the real edge pipeline fed by synthetic landmarks and telemetry, with a real uplink.

Coverage gaps are simulated at the transport: while a truck is in a gap, every request fails with a connection
error, so the outbox, the backoff and the late delivery run exactly as they would on a real pit network. The plan's
live script is scheduled only when ``go_live`` is called, from that moment on.
"""

from __future__ import annotations

import random
from collections.abc import Callable, Iterator
from pathlib import Path

import httpx
import numpy as np

from edge_agent.alarm.output import NullOutput
from edge_agent.compliance.rules import TelemetrySample
from edge_agent.delivery.uplink import DeliveryReport, Uplink
from edge_agent.landmarks.synthetic import SyntheticFrameSource, SyntheticLandmarkProvider
from edge_agent.landmarks.types import Frame
from edge_agent.objects.synthetic import SyntheticObjectDetector
from edge_agent.runtime.assemble import Wiring, assemble
from edge_agent.runtime.events import Identity
from edge_agent.runtime.pipeline import EdgePipeline
from edge_agent.storage.sqlite import MEMORY, connect
from guard_contracts.config import EdgeConfig
from guard_contracts.events import MAX_BATCH, EdgeEvent

from .clock import SimClock
from .operators import behaviour_for, injected
from .routes import TruckDrive
from .scenario import TruckPlan, later

LIVE_SEED_OFFSET = 7


class GapTransport(httpx.BaseTransport):
    def __init__(self, inner: httpx.BaseTransport, in_gap: Callable[[], bool]) -> None:
        self._inner = inner
        self._in_gap = in_gap

    def handle_request(self, request: httpx.Request) -> httpx.Response:
        if self._in_gap():
            raise httpx.ConnectError("simulated pit coverage gap", request=request)
        return self._inner.handle_request(request)

    def close(self) -> None:
        self._inner.close()


def seeded_hex(seed: int) -> Callable[[], str]:
    rng = random.Random(seed)
    return lambda: f"{rng.getrandbits(128):032x}"


class SimTruck:
    def __init__(
        self,
        plan: TruckPlan,
        config: EdgeConfig,
        clock: SimClock,
        duration_s: float,
        transport: httpx.BaseTransport,
        base_url: str,
        token: str,
        fps: float = 15.0,
        data_dir: Path | None = None,
        on_event: Callable[[EdgeEvent], None] | None = None,
    ) -> None:
        self.plan = plan
        self.clock = clock
        identity = Identity(plan.truck.device_id, plan.truck.truck_id, plan.operator.person_id)
        path = MEMORY if data_dir is None else data_dir / f"{plan.truck.device_id}.db"
        wiring = Wiring(
            clock=clock.epoch,
            rng=random.Random(plan.seed),
            new_hex=seeded_hex(plan.seed),
            on_event=on_event,
            detector=SyntheticObjectDetector(),
        )
        self.pipeline: EdgePipeline = assemble(
            identity, config, SyntheticLandmarkProvider(), connect(path), NullOutput(), clock.origin, wiring
        )
        self._behaviour = behaviour_for(plan.behaviour, duration_s, plan.seed)
        source = SyntheticFrameSource(self._behaviour, plan.face.face(), fps, duration_s, plan.seed)
        self._frames: Iterator[Frame] = source.frames()
        self._drive = TruckDrive(plan.driving, plan.seed)
        self._telemetry: Iterator[TelemetrySample] = self._drive.samples(duration_s)
        self._gaps = list(plan.coverage_gaps)
        self._live_rng = np.random.default_rng(plan.seed + LIVE_SEED_OFFSET)
        self._next_frame = next(self._frames, None)
        self._next_sample = next(self._telemetry, None)
        client = httpx.Client(base_url=base_url, transport=GapTransport(transport, self.in_gap))
        self._client = client
        self.uplink = Uplink(client, self.pipeline.outbox, token)

    def in_gap(self) -> bool:
        return any(start <= self.clock.t < start + length for start, length in self._gaps)

    def go_live(self) -> None:
        """Schedules the plan's live script from now on."""
        t0, live = self.clock.t, self.plan.live
        self._behaviour.inject(injected(live.operator_at(t0), self._live_rng))
        self._drive.arm(later(live.speeding, t0), later(live.ramp_stops, t0))
        self._gaps += later(live.coverage_gaps, t0)

    def advance(self, until_t: float) -> None:
        """Processes every frame and telemetry sample before ``until_t``, in time order."""
        while True:
            frame, sample = self._next_frame, self._next_sample
            frame_t = frame.t if frame is not None else float("inf")
            sample_t = sample.t if sample is not None else float("inf")
            if min(frame_t, sample_t) >= until_t:
                return
            if sample is not None and sample_t <= frame_t:
                self.pipeline.on_telemetry(sample)
                self._next_sample = next(self._telemetry, None)
            elif frame is not None:
                self.pipeline.on_frame(frame)
                self._next_frame = next(self._frames, None)

    def deliver(self) -> DeliveryReport:
        total = DeliveryReport()
        while True:
            report = self.uplink.deliver_once()
            total = DeliveryReport(
                total.sent + report.sent,
                total.delivered + report.delivered,
                total.rejected + report.rejected,
                total.retried + report.retried,
            )
            if report.sent < MAX_BATCH or report.retried:
                return total

    def send_heartbeat(self) -> bool:
        return self.uplink.send_heartbeat(self.pipeline.heartbeat(self.clock.now(), self.clock.t))

    def close(self) -> None:
        self._client.close()
