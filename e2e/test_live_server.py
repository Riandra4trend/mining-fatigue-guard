"""The same path over real sockets: uvicorn on a loopback port, cabs over HTTP, a dashboard over a WebSocket."""

from __future__ import annotations

import json
import logging
import socket
import threading
from collections.abc import Iterator
from datetime import UTC, datetime

import httpx
import pytest
import uvicorn
from websockets.sync.client import connect

from central_api.db import transaction
from central_api.main import create_app
from central_api.seed import seed_demo
from central_api.settings import CentralSettings
from fleet_sim.clock import SimClock
from fleet_sim.fleet import Cadence, Fleet, wait_until
from fleet_sim.operators import FACE_VARIANTS, OperatorScript
from fleet_sim.routes import DrivingScript
from fleet_sim.scenario import TruckPlan
from fleet_sim.truck import SimTruck
from guard_contracts.config import EdgeConfig
from guard_contracts.demo_fleet import OPERATORS, TRUCKS, demo_device_token, demo_supervisor_token

SUPERVISOR = "live-supervisor"
DEVICES = "live-device"


def free_port() -> int:
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return int(probe.getsockname()[1])


@pytest.fixture
def server() -> Iterator[tuple[str, SimClock]]:
    clock = SimClock(datetime(2026, 10, 13, 2, 0, tzinfo=UTC))
    settings = CentralSettings(
        database_url="sqlite://", demo_supervisor_token=SUPERVISOR, demo_device_token_prefix=DEVICES
    )
    app = create_app(settings, clock=clock.now, run_background=False)
    with transaction(app.state.sessions) as session:
        seed_demo(session, settings)
    port = free_port()
    instance = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port, log_config=None, access_log=False))
    thread = threading.Thread(target=instance.run, daemon=True)
    thread.start()
    assert wait_until(lambda: instance.started, 20.0)
    try:
        yield f"127.0.0.1:{port}", clock
    finally:
        instance.should_exit = True
        thread.join(timeout=10.0)


@pytest.mark.live
def test_cabs_and_a_dashboard_over_real_sockets(server: tuple[str, SimClock]) -> None:
    address, clock = server
    base = f"http://{address}"
    assert httpx.get(f"{base}/health").json()["status"] == "ok"
    token = demo_device_token(DEVICES, TRUCKS[0].device_id)
    config = EdgeConfig.model_validate(
        httpx.get(f"{base}/api/v1/edge/config", headers={"Authorization": f"Bearer {token}"}).json()
    )
    plan = TruckPlan(
        TRUCKS[0],
        OPERATORS[0],
        FACE_VARIANTS[1],
        OperatorScript(microsleeps=[(60.0, 1.5, False)]),
        DrivingScript("crusher"),
        [],
        9,
    )
    truck = SimTruck(plan, config, clock, 200.0, httpx.HTTPTransport(), base, token)
    with connect(f"ws://{address}/api/v1/ws") as dashboard:
        dashboard.send(json.dumps({"type": "auth", "token": demo_supervisor_token(SUPERVISOR, 0)}))
        assert json.loads(dashboard.recv(timeout=10))["type"] == "ready"
        fleet = Fleet([truck], clock)
        fleet.run_fast(120.0, Cadence(step_s=1.0, deliver_s=1.0, heartbeat_s=10.0))
        fleet.close()
        seen: list[dict[str, object]] = []
        while not any(message["type"] == "alert.upserted" for message in seen):
            seen.append(json.loads(dashboard.recv(timeout=10)))
    alert = next(message["alert"] for message in seen if message["type"] == "alert.upserted")
    assert isinstance(alert, dict) and alert["kind"] == "microsleep" and alert["truck_id"] == "HT-101"
    queue = httpx.get(
        f"{base}/api/v1/alerts", headers={"Authorization": f"Bearer {demo_supervisor_token(SUPERVISOR, 0)}"}
    )
    assert queue.json()[0]["severity"] == "critical"


@pytest.mark.live
def test_a_dashboard_that_leaves_before_signing_in_is_let_go_quietly(
    server: tuple[str, SimClock], caplog: pytest.LogCaptureFixture
) -> None:
    """A page reloaded before its socket signed in must not surface as a server error."""
    address, _ = server
    caplog.set_level(logging.INFO)
    with connect(f"ws://{address}/api/v1/ws"):
        pass
    assert wait_until(lambda: "dashboard left before signing in" in caplog.messages, 10.0)
    with connect(f"ws://{address}/api/v1/ws") as dashboard:
        dashboard.send(json.dumps({"type": "auth", "token": "wrong"}))
        assert json.loads(dashboard.recv(timeout=10))["code"] == "unauthenticated"
    assert not [record for record in caplog.records if record.levelno >= logging.ERROR]
