"""Store-and-forward: idempotency keys, backoff with jitter, restarts, priorities and how answers settle events."""

from __future__ import annotations

import json
import random
from pathlib import Path

import httpx
import pytest

from edge_agent.delivery.outbox import Backoff, Outbox, OutboxStatus
from edge_agent.delivery.uplink import EVENTS_PATH, Uplink
from edge_agent.storage.sqlite import MEMORY, connect


class Clock:
    def __init__(self) -> None:
        self.now = 1_000.0

    def __call__(self) -> float:
        return self.now


def payload(key: str) -> dict[str, object]:
    return {"idempotency_key": key, "kind": "microsleep"}


def make_outbox(path: Path | str = MEMORY, clock: Clock | None = None) -> Outbox:
    return Outbox(connect(path), clock=clock or Clock(), rng=random.Random(5), backoff=Backoff(base_s=1.0, cap_s=60.0))


def test_enqueueing_the_same_key_twice_keeps_one_event() -> None:
    outbox = make_outbox()
    assert outbox.enqueue("cab-1:a", 3, payload("cab-1:a"))
    assert not outbox.enqueue("cab-1:a", 3, payload("cab-1:a"))
    assert outbox.depth() == 1


def test_sequence_numbers_never_repeat_across_a_restart(tmp_path: Path) -> None:
    path = tmp_path / "cab.db"
    first = make_outbox(path)
    numbers = [first.next_sequence() for _ in range(3)]
    second = make_outbox(path)
    assert numbers == [0, 1, 2]
    assert second.next_sequence() == 3


def test_pending_events_survive_a_restart_with_their_keys(tmp_path: Path) -> None:
    path = tmp_path / "cab.db"
    make_outbox(path).enqueue("cab-1:a", 2, payload("cab-1:a"))
    reopened = make_outbox(path)
    due = reopened.due(10)
    assert [item.key for item in due] == ["cab-1:a"]
    assert due[0].payload == payload("cab-1:a")


def test_critical_events_are_delivered_first() -> None:
    outbox = make_outbox()
    outbox.enqueue("info", 1, payload("info"))
    outbox.enqueue("warning", 2, payload("warning"))
    outbox.enqueue("critical", 3, payload("critical"))
    assert [item.key for item in outbox.due(10)] == ["critical", "warning", "info"]


def test_backoff_grows_exponentially_is_capped_and_never_retries_immediately() -> None:
    backoff, rng = Backoff(base_s=1.0, cap_s=60.0), random.Random(1)
    for attempts, ceiling in [(1, 1.0), (2, 2.0), (3, 4.0), (6, 32.0), (10, 60.0)]:
        delays = [backoff.delay(attempts, rng) for _ in range(200)]
        assert min(delays) >= ceiling / 2 and max(delays) <= ceiling
        assert max(delays) - min(delays) > ceiling / 4


def test_a_failed_event_waits_for_its_backoff_before_it_is_due_again() -> None:
    clock = Clock()
    outbox = make_outbox(clock=clock)
    outbox.enqueue("cab-1:a", 3, payload("cab-1:a"))
    outbox.mark_retry(["cab-1:a"], "network: ConnectError")
    assert outbox.due(10) == []
    clock.now += 1.01
    assert [item.attempts for item in outbox.due(10)] == [1]


def test_delivered_events_are_pruned_after_their_retention() -> None:
    clock = Clock()
    outbox = make_outbox(clock=clock)
    outbox.enqueue("cab-1:a", 3, payload("cab-1:a"))
    outbox.mark_delivered(["cab-1:a"])
    clock.now += 100
    assert outbox.prune_delivered(older_than_s=50) == 1


def answering(handler: object) -> httpx.Client:
    return httpx.Client(base_url="http://central", transport=httpx.MockTransport(handler))  # type: ignore[arg-type]


def results(request: httpx.Request, overrides: dict[str, tuple[str, str | None]] | None = None) -> httpx.Response:
    body = json.loads(request.content)
    rows = []
    for event in body["events"]:
        key = event["idempotency_key"]
        status, code = (overrides or {}).get(key, ("accepted", None))
        rows.append({"idempotency_key": key, "status": status, "code": code})
    return httpx.Response(200, json={"results": rows})


def test_accepted_and_duplicate_events_are_settled_and_a_rejected_one_is_dead_lettered() -> None:
    outbox = make_outbox()
    for key in ("a", "b", "c"):
        outbox.enqueue(key, 2, payload(key))
    seen_auth: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen_auth.append(request.headers["Authorization"])
        assert request.url.path == EVENTS_PATH
        return results(request, {"b": ("duplicate", None), "c": ("rejected", "validation_error")})

    report = Uplink(answering(handler), outbox, "device-secret").deliver_once()
    assert (report.delivered, report.rejected, report.retried) == (2, 1, 0)
    assert outbox.status_of("a") == outbox.status_of("b") == OutboxStatus.DELIVERED
    assert outbox.status_of("c") == OutboxStatus.DEAD
    assert seen_auth == ["Bearer device-secret"]


@pytest.mark.parametrize("status", [500, 503, 429, 401])
def test_server_errors_throttling_and_bad_credentials_keep_events_for_retry(status: int) -> None:
    outbox = make_outbox()
    outbox.enqueue("a", 3, payload("a"))
    report = Uplink(answering(lambda request: httpx.Response(status)), outbox, "t").deliver_once()
    assert report.retried == 1 and outbox.status_of("a") == OutboxStatus.PENDING and outbox.depth() == 1


def test_a_dropped_connection_keeps_the_batch_and_the_same_keys_are_resent_later() -> None:
    clock = Clock()
    outbox = make_outbox(clock=clock)
    outbox.enqueue("a", 3, payload("a"))
    sent_keys: list[str] = []

    def flaky(request: httpx.Request) -> httpx.Response:
        sent_keys.extend(event["idempotency_key"] for event in json.loads(request.content)["events"])
        if len(sent_keys) == 1:
            raise httpx.ConnectError("pit link down")
        return results(request)

    uplink = Uplink(answering(flaky), outbox, "t")
    assert uplink.deliver_once().retried == 1
    clock.now += 5
    assert uplink.deliver_once().delivered == 1
    assert sent_keys == ["a", "a"]


def test_an_invalid_batch_is_split_until_the_bad_event_can_be_set_aside() -> None:
    clock = Clock()
    outbox = make_outbox(clock=clock)
    outbox.enqueue("good", 2, payload("good"))
    outbox.enqueue("bad", 2, payload("bad"))

    def strict(request: httpx.Request) -> httpx.Response:
        keys = [event["idempotency_key"] for event in json.loads(request.content)["events"]]
        return httpx.Response(422) if "bad" in keys else results(request)

    uplink = Uplink(answering(strict), outbox, "t")
    for _ in range(6):
        uplink.deliver_once()
        clock.now += 120
    assert outbox.status_of("good") == OutboxStatus.DELIVERED
    assert outbox.status_of("bad") == OutboxStatus.DEAD


def test_config_poll_returns_nothing_when_central_says_not_modified() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.headers["If-None-Match"] == '"4"'
        return httpx.Response(304)

    assert Uplink(answering(handler), make_outbox(), "t").fetch_config(4) is None
