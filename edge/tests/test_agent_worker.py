"""The delivery thread: it sends events and heartbeats, takes a new configuration and prunes confirmed events."""

from __future__ import annotations

import json
import random
import time
from collections.abc import Callable

import httpx

from edge_agent.delivery.outbox import Backoff, Outbox, OutboxStatus
from edge_agent.delivery.uplink import CONFIG_PATH, EVENTS_PATH, HEARTBEAT_PATH, Uplink
from edge_agent.runtime.agent import PRUNE_DELIVERED_S, UplinkWorker
from edge_agent.storage.sqlite import MEMORY, connect
from guard_contracts.config import EdgeConfig
from guard_contracts.demo_site import DEMO_SITE

DAY_AND_A_BIT_S = PRUNE_DELIVERED_S + 60.0


def wait_until(predicate: Callable[[], bool], timeout_s: float = 5.0) -> bool:
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        if predicate():
            return True
        time.sleep(0.05)
    return predicate()


def test_the_worker_delivers_beats_applies_config_and_prunes_old_confirmed_events() -> None:
    now = [1_000_000.0]
    outbox = Outbox(connect(MEMORY), clock=lambda: now[0], rng=random.Random(1), backoff=Backoff())
    outbox.enqueue("old", 2, {"idempotency_key": "old"})
    outbox.mark_delivered(["old"])
    now[0] += DAY_AND_A_BIT_S
    outbox.enqueue("fresh", 3, {"idempotency_key": "fresh"})
    paths: list[str] = []
    newer = EdgeConfig(version=7, site=DEMO_SITE)

    def central(request: httpx.Request) -> httpx.Response:
        paths.append(request.url.path)
        if request.url.path == EVENTS_PATH:
            keys = [event["idempotency_key"] for event in json.loads(request.content)["events"]]
            return httpx.Response(
                200, json={"results": [{"idempotency_key": key, "status": "accepted"} for key in keys]}
            )
        if request.url.path == CONFIG_PATH:
            return httpx.Response(200, content=newer.model_dump_json())
        return httpx.Response(200, json={"status": "ok"})

    client = httpx.Client(base_url="http://central", transport=httpx.MockTransport(central))
    received: list[EdgeConfig] = []
    worker = UplinkWorker(Uplink(client, outbox, "t"), lambda: None, 10.0, lambda: 1, received.append).start()
    try:
        assert wait_until(lambda: outbox.status_of("fresh") == OutboxStatus.DELIVERED and bool(received))
        assert outbox.status_of("old") is None
        assert received[0].version == 7
        assert EVENTS_PATH in paths and CONFIG_PATH in paths and HEARTBEAT_PATH not in paths
    finally:
        worker.stop()
        client.close()
