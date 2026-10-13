"""Simulator through the real edge pipeline to the real central API, over an unreliable link.

Three synthetic cabs drive for eight minutes of shift time: one dozes off twice, one looks down and speeds, one picks
up a phone and brakes hard. Their outboxes deliver through a transport that
drops a quarter of the requests before they arrive and loses a further fifth of the responses after the server has
stored the batch, the hardest case for idempotency. Every event any cab queued must be stored exactly once, every
episode must be exactly one alert, and the control room must see it live and be able to act on it.
"""

from __future__ import annotations

import random
from collections.abc import Iterator
from datetime import UTC, datetime

import httpx
import pytest
from fastapi.testclient import TestClient

from central_api.db import transaction
from central_api.main import create_app
from central_api.seed import seed_demo
from central_api.settings import CentralSettings
from fleet_sim.clock import SimClock
from fleet_sim.fleet import Cadence, Fleet
from fleet_sim.operators import FACE_VARIANTS, OperatorScript
from fleet_sim.routes import DrivingScript
from fleet_sim.scenario import TruckPlan
from fleet_sim.truck import SimTruck
from guard_contracts.config import EdgeConfig
from guard_contracts.demo_fleet import OPERATORS, TRUCKS, demo_device_token, demo_supervisor_token
from guard_contracts.events import EdgeEvent

SUPERVISOR = "e2e-supervisor"
DEVICES = "e2e-device"
ORIGIN = datetime(2026, 10, 13, 12, 0, tzinfo=UTC)
SHIFT_S = 480.0


class UnreliableLink(httpx.BaseTransport):
    """Forwards to the app through the test client, dropping requests before and responses after the server."""

    def __init__(self, client: TestClient, seed: int, drop_request: float = 0.25, drop_response: float = 0.2) -> None:
        self._client = client
        self._rng = random.Random(seed)
        self._drop_request, self._drop_response = drop_request, drop_response
        self.lost_responses = 0

    def handle_request(self, request: httpx.Request) -> httpx.Response:
        if self._rng.random() < self._drop_request:
            raise httpx.ConnectError("dropped on the way in", request=request)
        target = request.url.path + (f"?{request.url.query.decode()}" if request.url.query else "")
        answer = self._client.request(request.method, target, content=request.content, headers=dict(request.headers))
        if request.url.path.endswith("/ingest/events") and self._rng.random() < self._drop_response:
            self.lost_responses += 1
            raise httpx.ReadTimeout("response lost on the way back", request=request)
        return httpx.Response(
            answer.status_code, headers=list(answer.headers.items()), content=answer.content, request=request
        )


def plans() -> list[TruckPlan]:
    scripts = [
        (OperatorScript(microsleeps=[(150.0, 1.8, True), (215.0, 1.0, False)]), DrivingScript("crusher")),
        (OperatorScript(look_downs=[(110.0, 4.0)]), DrivingScript("dump", speeding=[(60.0, 40.0)])),
        (
            OperatorScript(phone_uses=[(250.0, 8.0)]),
            DrivingScript("crusher", start_offset_m=600.0, harsh_brakes=[100.0]),
        ),
    ]
    return [
        TruckPlan(
            TRUCKS[index], OPERATORS[index], FACE_VARIANTS[index], behaviour, driving, [(300.0, 60.0)], 50 + index
        )
        for index, (behaviour, driving) in enumerate(scripts)
    ]


@pytest.fixture
def world() -> Iterator[tuple[TestClient, SimClock, list[EdgeEvent]]]:
    clock = SimClock(ORIGIN)
    settings = CentralSettings(
        database_url="sqlite://", demo_supervisor_token=SUPERVISOR, demo_device_token_prefix=DEVICES
    )
    app = create_app(settings, clock=clock.now, run_background=False)
    with transaction(app.state.sessions) as session:
        seed_demo(session, settings)
    queued: list[EdgeEvent] = []
    with TestClient(app) as client:
        yield client, clock, queued


def test_events_survive_a_bad_link_exactly_once_and_reach_the_control_room_live(world) -> None:
    client, clock, queued = world
    supervisor = {"Authorization": f"Bearer {demo_supervisor_token(SUPERVISOR, 0)}"}
    first_token = demo_device_token(DEVICES, TRUCKS[0].device_id)
    config = EdgeConfig.model_validate(
        client.get("/api/v1/edge/config", headers={"Authorization": f"Bearer {first_token}"}).json()
    )
    links = [UnreliableLink(client, seed=index) for index in range(3)]
    trucks = [
        SimTruck(
            plan,
            config,
            clock,
            SHIFT_S + 120.0,
            link,
            "http://central",
            demo_device_token(DEVICES, plan.truck.device_id),
            on_event=queued.append,
        )
        for plan, link in zip(plans(), links, strict=True)
    ]
    fleet = Fleet(trucks, clock)
    with client.websocket_connect("/api/v1/ws") as socket:
        socket.send_json({"type": "auth", "token": SUPERVISOR})
        assert socket.receive_json()["type"] == "ready"
        fleet.run_fast(SHIFT_S, Cadence(step_s=1.0, deliver_s=2.0, heartbeat_s=10.0))
        fleet.run_fast(SHIFT_S + 120.0, Cadence(step_s=1.0, deliver_s=1.0, heartbeat_s=10.0))
        pushed_types = set()
        while "alert.upserted" not in pushed_types or "truck.updated" not in pushed_types:
            pushed_types.add(socket.receive_json()["type"])
    fleet.close()

    assert sum(link.lost_responses for link in links) > 0
    assert all(truck.pipeline.outbox.depth() == 0 for truck in trucks)
    stored = client.get("/api/v1/events", params={"limit": 500}, headers=supervisor).json()
    assert len(stored) == len({event.idempotency_key for event in queued}) == len(queued)

    episodes = {(event.device_id, event.episode_id) for event in queued if event.episode_id}
    alerts = client.get("/api/v1/alerts", params={"scope": "recent", "limit": 500}, headers=supervisor).json()
    assert len(alerts) == len(episodes)
    sleepy = [alert for alert in alerts if alert["truck_id"] == "HT-101"]
    assert len(sleepy) == 1 and sleepy[0]["severity"] == "critical" and sleepy[0]["occurrences"] >= 2
    assert {"microsleep", "head_nod"} <= set(sleepy[0]["causes"])
    kinds = {alert["kind"] for alert in alerts}
    assert {"eyes_off_road", "overspeed", "phone_use"} <= kinds
    assert any(event["kind"] == "harsh_braking" for event in stored)

    queue = client.get("/api/v1/alerts", headers=supervisor).json()
    assert queue[0]["truck_id"] == "HT-101" and queue[0]["state"] == "cleared_unacknowledged"
    assert {"alert.upserted", "truck.updated"} <= pushed_types
    response = client.post(
        f"/api/v1/alerts/{queue[0]['id']}/acknowledge",
        headers=supervisor,
        json={"action": "stop_truck", "note": "Parked at the bay"},
    )
    assert response.status_code == 200 and response.json()["state"] == "closed"

    trucks_out = {row["truck_id"]: row for row in client.get("/api/v1/trucks", headers=supervisor).json()}
    assert all(trucks_out[f"HT-10{n}"]["connectivity"] == "online" for n in (1, 2, 3))
    assert trucks_out["HT-101"]["config_version"] == config.version
    report = client.get("/api/v1/reports/shift", params={"shift": "night", "day": "2026-10-13"}, headers=supervisor)
    assert report.json()["alerts"] == len(alerts)
