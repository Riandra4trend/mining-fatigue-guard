"""Fleet connectivity, the shift report, versioned thresholds, retention and the health contract."""

from __future__ import annotations

from datetime import UTC, date, datetime, timedelta

from central_support import START, Api, Cab

from central_api.db import transaction
from central_api.models import EventRow
from central_api.services.retention import purge
from central_api.shifts import WIB, shift_at
from guard_contracts.enums import ShiftName


def test_health_serves_status_and_the_product_version(api: Api) -> None:
    body = api.client.get("/health").json()
    assert (body["status"], body["service"], body["version"], body["database"]) == ("ok", "central", "0.1.0", "ok")


def test_unknown_routes_answer_with_the_error_envelope_and_a_request_id(api: Api) -> None:
    response = api.client.get("/api/v1/nothing-here", headers={"X-Request-ID": "abc12345-req"})
    assert response.status_code == 404
    assert response.json() == {
        "error": {"code": "not_found", "message": "Not found.", "details": None, "request_id": "abc12345-req"}
    }


def test_a_silent_truck_turns_delayed_then_offline_and_its_state_becomes_unknown(api: Api, cab: Cab) -> None:
    api.client.post("/api/v1/ingest/heartbeat", json=cab.heartbeat(START, state="normal"), headers=api.device())
    assert api.get("/api/v1/trucks/HT-101")["connectivity"] == "online"
    api.clock.advance(60)
    delayed = api.get("/api/v1/trucks/HT-101")
    assert (delayed["connectivity"], delayed["state"]) == ("delayed", "normal")
    api.clock.advance(120)
    offline = api.get("/api/v1/trucks/HT-101")
    assert (offline["connectivity"], offline["state"]) == ("offline", "unknown")
    never = api.get("/api/v1/trucks/HT-112")
    assert (never["connectivity"], never["state"], never["last_heartbeat_at"]) == ("offline", "unknown", None)


def test_the_truck_list_counts_open_alerts_with_their_top_severity(api: Api, cab: Cab) -> None:
    api.send(
        [
            cab.event("overspeed", "episode_opened", START, episode="a"),
            cab.event("microsleep", "episode_opened", START, episode="b"),
        ]
    )
    truck = next(row for row in api.get("/api/v1/trucks") if row["truck_id"] == "HT-101")
    assert (truck["open_alerts"], truck["top_severity"]) == (2, "critical")
    assert len(api.get("/api/v1/trucks")) == 12


def test_night_shifts_cross_midnight_in_site_time() -> None:
    late_evening = datetime(2026, 10, 13, 23, 30, tzinfo=WIB)
    early_morning = datetime(2026, 10, 14, 4, 10, tzinfo=WIB)
    for moment in (late_evening, early_morning):
        window = shift_at(moment)
        assert (window.name, window.day) == (ShiftName.NIGHT, date(2026, 10, 13))
    assert shift_at(early_morning).hour_of(early_morning) == 11
    assert shift_at(datetime(2026, 10, 14, 6, 0, tzinfo=WIB)).name == ShiftName.DAY


def test_the_shift_report_buckets_alerts_by_hour_of_shift_and_operator(api: Api) -> None:
    night = datetime(2026, 10, 13, 18, 0, tzinfo=WIB)
    first, second = Cab(), Cab(device_id="cab-ht102", truck_id="HT-102", operator_id="OP-002")
    api.clock.now = night + timedelta(hours=9, minutes=30)
    api.send(
        [
            first.event(
                "microsleep", "episode_opened", night + timedelta(hours=8, minutes=5), episode="a", occurrences=2
            ),
            first.event("harsh_braking", "record", night + timedelta(hours=2)),
        ]
    )
    api.send(
        [second.event("overspeed", "episode_opened", night + timedelta(minutes=30), episode="b")], device_id="cab-ht102"
    )
    alert_id = next(alert["id"] for alert in api.queue() if alert["truck_id"] == "HT-101")
    api.clock.now = night + timedelta(hours=8, minutes=5, seconds=45)
    api.acknowledge(alert_id, "stop_truck")
    report = api.get("/api/v1/reports/shift", shift="night", day="2026-10-13")
    hours = {bucket["hour"]: bucket for bucket in report["by_hour"]}
    assert (report["alerts"], report["critical"], report["records"]) == (2, 1, 1)
    assert hours[9]["critical"] == 1 and hours[1]["warning"] == 1 and hours[3]["info"] == 1
    budi = next(row for row in report["operators"] if row["operator_id"] == "OP-001")
    assert (budi["operator_name"], budi["microsleeps"], budi["harsh_events"], budi["peak_hour"]) == ("Budi S.", 2, 1, 9)
    assert report["acknowledgements"]["acknowledged"] == 1
    assert report["acknowledgements"]["median_s"] == 45.0
    assert report["acknowledgements"]["by_action"] == {"stop_truck": 1}


def test_ten_alarms_in_ten_minutes_count_as_a_flood(api: Api) -> None:
    cabs = [Cab(device_id=f"cab-ht{100 + n}", truck_id=f"HT-{100 + n}") for n in range(1, 12)]
    base = datetime(2026, 10, 13, 20, 0, tzinfo=WIB)
    api.clock.now = base + timedelta(minutes=30)
    for index, cab in enumerate(cabs):
        api.send(
            [cab.event("overspeed", "episode_opened", base + timedelta(seconds=40 * index))], device_id=cab.device_id
        )
    report = api.get("/api/v1/reports/shift", shift="night", day="2026-10-13")
    assert (report["peak_alerts_10min"], report["flood_windows"]) == (11, 1)


def test_threshold_changes_are_versioned_and_served_to_cabs_with_an_etag(api: Api, cab: Cab) -> None:
    edge = api.client.get("/api/v1/edge/config", headers=api.device())
    assert edge.status_code == 200 and edge.headers["ETag"] == '"1"'
    assert edge.json()["site"]["id"] == "bukit-merah"
    unchanged = api.client.get("/api/v1/edge/config", headers={**api.device(), "If-None-Match": '"1"'})
    assert unchanged.status_code == 304
    document = api.get("/api/v1/config")["document"]
    document["fatigue"]["perclos_caution"] = 0.2
    updated = api.client.put("/api/v1/config", json=document, headers=api.supervisor())
    assert (updated.json()["version"], updated.json()["created_by"]) == (2, "Ana W.")
    assert api.client.get("/api/v1/edge/config", headers=api.device()).json()["fatigue"]["perclos_caution"] == 0.2
    api.client.post("/api/v1/ingest/heartbeat", json=cab.heartbeat(START, config_version=2), headers=api.device())
    assert (api.get("/api/v1/config")["trucks_on_version"], api.get("/api/v1/config")["trucks_reporting"]) == (1, 1)


def test_inconsistent_thresholds_are_refused(api: Api) -> None:
    document = api.get("/api/v1/config")["document"]
    document["fatigue"]["perclos_clear"] = 0.5
    response = api.client.put("/api/v1/config", json=document, headers=api.supervisor())
    assert response.status_code == 422 and response.json()["error"]["code"] == "validation_error"


def test_retention_drops_snapshots_first_and_events_only_once_their_alert_is_finished(api: Api, cab: Cab) -> None:
    jpeg = "/9j/4AAQSkZJRgABAQ=="
    old = START - timedelta(days=10)
    api.clock.now = old + timedelta(seconds=5)
    api.send(
        [
            cab.event(
                "microsleep",
                "episode_opened",
                old,
                snapshot={"jpeg_base64": jpeg, "width": 320, "height": 240, "blurred": True},
            )
        ]
    )
    sessions = api.client.app.state.sessions  # type: ignore[attr-defined]
    with transaction(sessions) as session:
        report = purge(session, datetime(2026, 10, 13, 13, 0, tzinfo=UTC), snapshot_days=7, event_days=180)
        remaining = session.query(EventRow).one()
    assert (report.snapshots_removed, report.events_deleted) == (1, 0)
    assert remaining.snapshot_jpeg is None
    months_later = datetime(2027, 6, 1, tzinfo=UTC)
    with transaction(sessions) as session:
        waiting = purge(session, months_later, snapshot_days=7, event_days=180)
    assert (waiting.events_deleted, waiting.alerts_deleted) == (0, 0)
    api.send([cab.event("microsleep", "episode_cleared", old + timedelta(seconds=20))])
    assert api.acknowledge(api.queue()[0]["id"], "stop_truck").status_code == 200
    with transaction(sessions) as session:
        finished = purge(session, months_later, snapshot_days=7, event_days=180)
    assert (finished.events_deleted, finished.alerts_deleted) == (2, 1)
