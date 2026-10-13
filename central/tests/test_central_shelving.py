"""Shelving (ANSI/ISA-18.2): time-limited, with a reason, never for alarms that mean danger, and it ends by itself."""

from __future__ import annotations

from datetime import timedelta
from typing import Any

from central_support import START, SUPERVISOR_TOKEN, Api, Cab

from central_api.background import expired_shelf_messages

REASON = "Camera bracket loose on HT-101, workshop booked"


def shelve(api: Api, alert_id: int, minutes: int = 60, reason: str = REASON) -> Any:
    return api.client.post(
        f"/api/v1/alerts/{alert_id}/shelve", json={"minutes": minutes, "reason": reason}, headers=api.supervisor()
    )


def eyes_off_road(api: Api, cab: Cab, episode: str, minutes: float = 0.0) -> int:
    api.send([cab.event("eyes_off_road", "episode_opened", START + timedelta(minutes=minutes), episode=episode)])
    return next(alert["id"] for alert in api.get("/api/v1/alerts", scope="recent") if alert["kind"] == "eyes_off_road")


def test_a_shelved_alarm_leaves_the_queue_and_is_listed_as_shelved(api: Api, cab: Cab) -> None:
    alert_id = eyes_off_road(api, cab, "a")
    response = shelve(api, alert_id)
    assert response.status_code == 200
    shelf = response.json()
    assert (shelf["truck_id"], shelf["kind"], shelf["shelved_by"], shelf["active"]) == (
        "HT-101",
        "eyes_off_road",
        "Ana W.",
        True,
    )
    assert shelf["until"].startswith("2026-10-13T14:00:00") and shelf["hidden_alerts"] == 1
    assert api.queue() == []
    hidden = api.get("/api/v1/alerts", scope="shelved")
    assert [alert["id"] for alert in hidden] == [alert_id] and hidden[0]["shelved_until"] is not None
    assert [row["reason"] for row in api.get("/api/v1/shelves")] == [REASON]
    truck = api.get("/api/v1/trucks/HT-101")
    assert (truck["open_alerts"], truck["shelved_alerts"]) == (0, 1)


def test_new_episodes_of_a_shelved_point_stay_out_but_other_alarms_still_come_in(api: Api, cab: Cab) -> None:
    shelve(api, eyes_off_road(api, cab, "a"))
    api.send([cab.event("eyes_off_road", "episode_opened", START + timedelta(minutes=5), episode="b")])
    api.send([cab.event("overspeed", "episode_opened", START + timedelta(minutes=6), episode="c")])
    assert [alert["kind"] for alert in api.queue()] == ["overspeed"]
    assert len(api.get("/api/v1/alerts", scope="shelved")) == 2


def test_alarms_that_mean_danger_and_advisories_cannot_be_shelved(api: Api, cab: Cab) -> None:
    api.send([cab.event("microsleep", "episode_opened", START, episode="m")])
    api.send([cab.event("slow_blinks", "episode_opened", START, episode="s")])
    for alert in api.get("/api/v1/alerts", scope="recent"):
        response = shelve(api, alert["id"])
        assert response.status_code == 409 and response.json()["error"]["code"] == "not_shelvable"
        assert alert["shelvable"] is False


def test_shelving_needs_a_reason_a_time_limit_and_happens_once(api: Api, cab: Cab) -> None:
    alert_id = eyes_off_road(api, cab, "a")
    for minutes, reason in ((60, "  "), (300, REASON), (5, REASON)):
        response = shelve(api, alert_id, minutes, reason)
        assert response.status_code == 422 and response.json()["error"]["code"] == "validation_error"
    assert shelve(api, alert_id).status_code == 200
    again = shelve(api, alert_id)
    assert again.status_code == 409 and again.json()["error"]["code"] == "already_shelved"
    assert shelve(api, 9999).status_code == 404


def test_a_shelf_ends_by_itself_and_the_alarm_returns_with_one_announcement(api: Api, cab: Cab) -> None:
    alert_id = eyes_off_road(api, cab, "a")
    shelve(api, alert_id, minutes=30)
    app = api.client.app  # type: ignore[attr-defined]
    assert expired_shelf_messages(app) == []
    api.clock.advance(31 * 60)
    assert [alert["id"] for alert in api.queue()] == [alert_id]
    messages = expired_shelf_messages(app)
    assert [message["type"] for message in messages] == ["shelf.updated", "alert.upserted"]
    assert messages[0]["shelf"]["active"] is False and messages[1]["alert"]["shelved_until"] is None
    assert expired_shelf_messages(app) == []
    assert api.get("/api/v1/shelves") == []


def test_unshelving_early_brings_the_alarm_back_and_is_recorded(api: Api, cab: Cab) -> None:
    alert_id = eyes_off_road(api, cab, "a")
    shelf_id = shelve(api, alert_id).json()["id"]
    response = api.client.post(f"/api/v1/shelves/{shelf_id}/unshelve", headers=api.supervisor(1))
    assert response.status_code == 200
    assert (response.json()["active"], response.json()["ended_by"]) == (False, "Hendra L.")
    assert [alert["id"] for alert in api.queue()] == [alert_id]
    again = api.client.post(f"/api/v1/shelves/{shelf_id}/unshelve", headers=api.supervisor())
    assert again.status_code == 409 and again.json()["error"]["code"] == "shelf_ended"
    assert api.client.post("/api/v1/shelves/999/unshelve", headers=api.supervisor()).status_code == 404


def test_shelving_is_pushed_live_and_counted_in_the_shift_report(api: Api, cab: Cab) -> None:
    alert_id = eyes_off_road(api, cab, "a")
    with api.client.websocket_connect("/api/v1/ws") as socket:
        socket.send_json({"type": "auth", "token": SUPERVISOR_TOKEN})
        socket.receive_json()
        shelve(api, alert_id)
        shelf, alert = socket.receive_json(), socket.receive_json()
    assert (shelf["type"], shelf["shelf"]["hidden_alerts"]) == ("shelf.updated", 1)
    assert (alert["type"], alert["alert"]["id"]) == ("alert.upserted", alert_id)
    assert alert["alert"]["shelved_until"] is not None
    report = api.get("/api/v1/reports/shift", shift="night", day="2026-10-13")
    assert report["shelves"] == 1
