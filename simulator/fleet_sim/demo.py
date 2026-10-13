"""The demo: the central API on a loopback port, a backfilled shift, then a live fleet paced to real time.

Everything runs in one process to keep memory low: uvicorn on a worker thread, the cabs on the main thread. The cabs
talk to the API over real HTTP with their device tokens, fetch their configuration first, and the API reads the
simulation clock, so the backfilled history carries the times it happened.
"""

from __future__ import annotations

import logging
import threading
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path

import httpx
import uvicorn

from central_api.db import transaction
from central_api.main import create_app
from central_api.seed import seed_demo
from central_api.settings import CentralSettings
from guard_contracts.config import EdgeConfig
from guard_contracts.demo_fleet import demo_device_token, demo_supervisor_token

from .clock import SimClock
from .fleet import Cadence, Fleet, wait_until
from .responder import Responder
from .scenario import demo_plans
from .truck import SimTruck

log = logging.getLogger(__name__)

BACKFILL = Cadence(step_s=1.0, deliver_s=5.0, heartbeat_s=None)
LIVE = Cadence(step_s=0.5, deliver_s=1.0, heartbeat_s=10.0)
RESPOND_EVERY_S = 5.0
PROGRESS_EVERY_S = 600.0


@dataclass(frozen=True, slots=True)
class DemoOptions:
    port: int
    trucks: int
    backfill_minutes: float
    live_minutes: float
    database: Path
    fps: float
    fresh: bool


def _serve(app: object, port: int) -> tuple[uvicorn.Server, threading.Thread]:
    server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port, log_config=None, access_log=False))  # type: ignore[arg-type]
    thread = threading.Thread(target=server.run, name="central", daemon=True)
    thread.start()
    if not wait_until(lambda: server.started, 20.0):
        raise RuntimeError("the central API did not start")
    return server, thread


def run_demo(options: DemoOptions, stop: threading.Event) -> None:
    if options.fresh:
        for suffix in ("", "-wal", "-shm"):
            Path(f"{options.database}{suffix}").unlink(missing_ok=True)
    backfill_s = options.backfill_minutes * 60.0
    clock = SimClock(datetime.now(UTC) - timedelta(seconds=backfill_s))
    settings = CentralSettings(database_url=f"sqlite:///{options.database.as_posix()}", port=options.port)
    app = create_app(settings, clock=clock.now)
    with transaction(app.state.sessions) as session:
        seed_demo(session, settings)
    server, thread = _serve(app, options.port)
    base_url = f"http://127.0.0.1:{options.port}"
    plans = demo_plans(options.trucks, backfill_s)
    first_token = demo_device_token(settings.demo_device_token_prefix, plans[0].truck.device_id)
    with httpx.Client(base_url=base_url) as probe:
        config = EdgeConfig.model_validate(
            probe.get("/api/v1/edge/config", headers={"Authorization": f"Bearer {first_token}"}).json()
        )
    duration = backfill_s + options.live_minutes * 60.0 + 600.0
    trucks = [
        SimTruck(
            plan,
            config,
            clock,
            duration,
            httpx.HTTPTransport(),
            base_url,
            demo_device_token(settings.demo_device_token_prefix, plan.truck.device_id),
            fps=options.fps,
        )
        for plan in plans
    ]
    supervisor_client = httpx.Client(base_url=base_url)
    responder = Responder(
        supervisor_client, demo_supervisor_token(settings.demo_supervisor_token, 0), clock, (25.0, 240.0), seed=7
    )
    marks = {"respond": 0.0, "progress": 0.0}

    def tick() -> None:
        if clock.t >= marks["respond"]:
            responder.tick()
            marks["respond"] = clock.t + RESPOND_EVERY_S
        if clock.t >= marks["progress"]:
            log.info(
                "simulation progress",
                extra={"sim_minutes": round(clock.t / 60, 1), "acknowledged": responder.acknowledged},
            )
            marks["progress"] = clock.t + PROGRESS_EVERY_S

    fleet = Fleet(trucks, clock, on_tick=tick)
    try:
        log.info("backfilling the shift", extra={"minutes": options.backfill_minutes, "trucks": len(trucks)})
        fleet.run_fast(backfill_s, BACKFILL)
        fleet.catch_up(BACKFILL)
        for truck in trucks:
            truck.go_live()
        responder.set_delay((150.0, 420.0))
        log.info("fleet live", extra={"url": base_url, "minutes": options.live_minutes})
        fleet.run_paced(options.live_minutes * 60.0, LIVE, stop)
    finally:
        fleet.close()
        supervisor_client.close()
        server.should_exit = True
        thread.join(timeout=10.0)
        log.info("demo stopped")
