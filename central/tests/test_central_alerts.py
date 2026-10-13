"""The alarm queue and the acknowledgement workflow: who, when and what was done, and re-alarms."""

from __future__ import annotations

from datetime import timedelta

from central_support import START, Api, Cab


def test_the_queue_puts_unacknowledged_critical_alarms_first_and_the_longest_wait_first(api: Api) -> None:
    trucks = {name: Cab(device_id=f"cab-ht{name}", truck_id=f"HT-{name}") for name in ("101", "102", "103", "104")}
    api.send([trucks["101"].event("overspeed", "episode_opened", START)], device_id="cab-ht101")
    api.send([trucks["102"].event("microsleep", "episode_opened", START + timedelta(minutes=2))], device_id="cab-ht102")
    api.send([trucks["103"].event("microsleep", "episode_opened", START + timedelta(minutes=1))], device_id="cab-ht103")
    api.send(
        [trucks["104"].event("eyes_off_road", "episode_opened", START + timedelta(minutes=3))], device_id="cab-ht104"
    )
    first = api.queue()
    api.acknowledge(first[0]["id"])
    order = [(alert["truck_id"], alert["severity"], alert["state"]) for alert in api.queue()]
    assert [truck for truck, _, _ in order] == ["HT-102", "HT-101", "HT-104", "HT-103"]
    assert order[0] == ("HT-102", "critical", "active_unacknowledged")
    assert order[-1] == ("HT-103", "critical", "active_acknowledged")


def test_an_acknowledgement_records_who_when_and_the_action(api: Api, cab: Cab) -> None:
    api.send([cab.event("microsleep", "episode_opened", START)])
    alert_id = api.queue()[0]["id"]
    api.clock.advance(42)
    response = api.acknowledge(alert_id, "radio_call", "Operator answered, stopping at the next bay")
    assert response.status_code == 200
    body = response.json()
    assert (body["acknowledged_by"], body["ack_action"], body["state"]) == (
        "Ana W.",
        "radio_call",
        "active_acknowledged",
    )
    assert body["acknowledged_at"].startswith("2026-10-13T13:00:42")
    detail = api.get(f"/api/v1/alerts/{alert_id}")
    assert [(ack["supervisor_name"], ack["action"]) for ack in detail["acknowledgements"]] == [("Ana W.", "radio_call")]


def test_a_second_acknowledgement_is_refused(api: Api, cab: Cab) -> None:
    api.send([cab.event("microsleep", "episode_opened", START)])
    alert_id = api.queue()[0]["id"]
    assert api.acknowledge(alert_id).status_code == 200
    second = api.acknowledge(alert_id, "stop_truck", index=1)
    assert second.status_code == 409
    assert second.json()["error"]["code"] == "already_acknowledged"


def test_a_false_alarm_needs_a_note_and_says_which_field(api: Api, cab: Cab) -> None:
    api.send([cab.event("eyes_off_road", "episode_opened", START)])
    response = api.acknowledge(api.queue()[0]["id"], "false_alarm", "  ")
    assert response.status_code == 422
    error = response.json()["error"]
    assert error["code"] == "validation_error"
    assert error["details"][0]["loc"] == "body"
    assert api.acknowledge(api.queue()[0]["id"], "false_alarm", "Mirror check at the crusher").status_code == 200


def test_an_escalation_after_acknowledgement_needs_a_new_acknowledgement(api: Api, cab: Cab) -> None:
    api.send([cab.event("perclos_high", "episode_opened", START)])
    alert_id = api.queue()[0]["id"]
    api.acknowledge(alert_id, "operator_swap", "Relief operator on the way")
    escalated = cab.event(
        "microsleep",
        "episode_updated",
        START + timedelta(seconds=90),
        occurrences=2,
        causes=["perclos_high", "microsleep"],
    )
    api.send([escalated])
    alert = api.queue()[0]
    assert (alert["id"], alert["state"], alert["severity"], alert["realarmed"]) == (
        alert_id,
        "active_unacknowledged",
        "critical",
        True,
    )
    assert api.acknowledge(alert_id, "stop_truck").status_code == 200
    history = api.get(f"/api/v1/alerts/{alert_id}")["acknowledgements"]
    assert [(ack["action"], ack["severity"]) for ack in history] == [
        ("operator_swap", "warning"),
        ("stop_truck", "critical"),
    ]


def test_a_cleared_alarm_stays_in_the_queue_until_acknowledged(api: Api, cab: Cab) -> None:
    api.send(
        [
            cab.event("microsleep", "episode_opened", START),
            cab.event("microsleep", "episode_cleared", START + timedelta(seconds=20)),
        ]
    )
    alert = api.queue()[0]
    assert alert["state"] == "cleared_unacknowledged"
    api.acknowledge(alert["id"])
    assert api.queue() == []
    recent = api.get("/api/v1/alerts", scope="recent")
    assert recent[0]["state"] == "closed"


def test_advisories_cannot_be_acknowledged_and_unknown_alerts_are_404(api: Api, cab: Cab) -> None:
    api.send([cab.event("slow_blinks", "episode_opened", START)])
    advisory = api.get("/api/v1/alerts", scope="recent")[0]
    assert advisory["state"] == "advisory"
    assert api.acknowledge(advisory["id"]).json()["error"]["code"] == "not_acknowledgeable"
    missing = api.client.get("/api/v1/alerts/9999", headers=api.supervisor())
    assert missing.status_code == 404 and missing.json()["error"]["code"] == "not_found"


def test_alert_detail_carries_the_signal_trace_and_the_episode_timeline(api: Api, cab: Cab) -> None:
    trace = {
        "hz": 5.0,
        "start_offset_s": -11.8,
        "closure": [0.0, 0.2, 1.0],
        "pitch_deg": [0.0, -4.0, -12.0],
        "yaw_deg": [1.0, 1.0, 0.5],
    }
    api.send([cab.event("microsleep", "episode_opened", START, trace=trace)])
    detail = api.get(f"/api/v1/alerts/{api.queue()[0]['id']}")
    assert detail["trace"]["closure"] == [0.0, 0.2, 1.0]
    assert [event["type"] for event in detail["events"]] == ["episode_opened"]
    assert detail["snapshot"] is None and detail["operator_name"] == "Budi S."


def test_supervisor_endpoints_need_a_supervisor_token(api: Api) -> None:
    for path in ("/api/v1/alerts", "/api/v1/trucks", "/api/v1/reports/shift", "/api/v1/site", "/api/v1/config"):
        assert api.client.get(path).status_code == 401
        assert api.client.get(path, headers=api.device()).status_code == 401


def test_peaks_survive_later_events_and_the_trace_is_the_escalation_one(api: Api, cab: Cab) -> None:
    escalation_trace = {
        "hz": 5.0,
        "start_offset_s": -0.4,
        "offsets_s": [-0.4, -0.2, 0.0],
        "closure": [0.1, 0.9, 1.0],
        "pitch_deg": [0.0, -5.0, -9.0],
        "yaw_deg": [0.0, 0.0, 0.0],
    }
    calm_trace = {**escalation_trace, "closure": [0.0, 0.0, 0.0]}
    api.send(
        [
            cab.event(
                "microsleep",
                "episode_opened",
                START,
                metrics={"closed_s": 0.53, "peak_closed_s": 0.53},
                trace=escalation_trace,
            ),
            cab.event(
                "microsleep",
                "episode_cleared",
                START + timedelta(seconds=18),
                metrics={"closed_s": 0.0, "peak_closed_s": 1.9},
                trace=calm_trace,
            ),
        ]
    )
    detail = api.get(f"/api/v1/alerts/{api.queue()[0]['id']}")
    assert detail["metrics"]["peak_closed_s"] == 1.9 and detail["metrics"]["closed_s"] == 0.53
    assert detail["trace"]["closure"] == [0.1, 0.9, 1.0]
