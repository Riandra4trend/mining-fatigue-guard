"""Device ingest: authentication, idempotency, per-event validation, late and out-of-order delivery."""

from __future__ import annotations

from datetime import timedelta

from central_support import START, Api, Cab


def test_events_need_a_valid_device_token(api: Api, cab: Cab) -> None:
    body = {"events": [cab.event("microsleep", "episode_opened", START)]}
    missing = api.client.post("/api/v1/ingest/events", json=body)
    wrong = api.client.post("/api/v1/ingest/events", json=body, headers={"Authorization": "Bearer nope"})
    supervisor = api.client.post("/api/v1/ingest/events", json=body, headers=api.supervisor())
    for response in (missing, wrong, supervisor):
        assert response.status_code == 401
        assert response.json()["error"]["code"] == "unauthenticated"
        assert response.headers["WWW-Authenticate"] == "Bearer"


def test_a_resent_event_is_stored_once_and_reported_as_duplicate(api: Api, cab: Cab) -> None:
    event = cab.event("microsleep", "episode_opened", START)
    assert api.send([event]) == [{"idempotency_key": event["idempotency_key"], "status": "accepted", "code": None}]
    assert api.send([event, event])[0]["status"] == "duplicate"
    assert len(api.get("/api/v1/events")) == 1
    assert len(api.queue()) == 1


def test_one_bad_event_is_rejected_without_losing_the_rest_of_the_batch(api: Api, cab: Cab) -> None:
    good = cab.event("overspeed", "episode_opened", START, episode="ep-9")
    broken = {**cab.event("microsleep", "episode_opened", START), "occurred_at": "yesterday"}
    foreign = cab.event("microsleep", "episode_opened", START, episode="ep-3", device_id="cab-ht102")
    results = api.send([good, broken, foreign])
    assert [result["status"] for result in results] == ["accepted", "rejected", "rejected"]
    assert [result["code"] for result in results] == [None, "validation_error", "device_mismatch"]


def test_a_batch_over_the_limit_is_refused_with_the_error_envelope(api: Api, cab: Cab) -> None:
    events = [cab.event("harsh_braking", "record", START) for _ in range(51)]
    response = api.client.post("/api/v1/ingest/events", json={"events": events}, headers=api.device())
    assert response.status_code == 413
    error = response.json()["error"]
    assert error["code"] == "batch_too_large" and error["details"] == {"max": 50}
    assert error["request_id"] == response.headers["X-Request-ID"]


def test_events_delivered_after_a_coverage_gap_are_marked_late_not_fresh(api: Api, cab: Cab) -> None:
    api.clock.advance(15 * 60)
    api.send([cab.event("microsleep", "episode_opened", START)])
    alert = api.queue()[0]
    assert alert["late"] is True
    assert alert["delay_s"] == 900.0
    assert alert["opened_at"].startswith("2026-10-13T13:00:00")


def test_out_of_order_delivery_builds_the_same_alert(api: Api, cab: Cab) -> None:
    opened = cab.event("perclos_high", "episode_opened", START)
    escalated = cab.event(
        "microsleep",
        "episode_updated",
        START + timedelta(seconds=20),
        occurrences=2,
        causes=["perclos_high", "microsleep"],
    )
    cleared = cab.event(
        "microsleep",
        "episode_cleared",
        START + timedelta(seconds=45),
        occurrences=2,
        causes=["perclos_high", "microsleep"],
    )
    api.send([cleared])
    api.send([escalated, opened])
    alert = api.queue()[0]
    assert (alert["kind"], alert["severity"], alert["occurrences"]) == ("microsleep", "critical", 2)
    assert alert["causes"] == ["perclos_high", "microsleep"]
    assert alert["state"] == "cleared_unacknowledged"
    assert alert["opened_at"].startswith("2026-10-13T13:00:00")


def test_a_heartbeat_updates_the_truck_and_an_older_one_is_ignored(api: Api, cab: Cab) -> None:
    newer = cab.heartbeat(START + timedelta(seconds=10), state="caution")
    older = cab.heartbeat(START, state="normal")
    for beat in (newer, older):
        response = api.client.post("/api/v1/ingest/heartbeat", json=beat, headers=api.device())
        assert response.status_code == 200
    truck = api.get("/api/v1/trucks/HT-101")
    assert truck["state"] == "caution" and truck["connectivity"] == "online"


def test_a_device_cannot_report_for_another_truck(api: Api, cab: Cab) -> None:
    beat = Cab(device_id="cab-ht101", truck_id="HT-105").heartbeat(START)
    response = api.client.post("/api/v1/ingest/heartbeat", json=beat, headers=api.device())
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "device_mismatch"


def test_info_records_are_kept_but_never_enter_the_alarm_queue(api: Api, cab: Cab) -> None:
    api.send([cab.event("harsh_braking", "record", START, metrics={"peak_g": 0.34})])
    assert api.queue() == []
    events = api.get("/api/v1/events", truck_id="HT-101")
    assert [(event["kind"], event["metrics"]["peak_g"]) for event in events] == [("harsh_braking", 0.34)]
