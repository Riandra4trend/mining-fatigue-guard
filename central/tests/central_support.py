"""Helpers shared by the central API tests and the end-to-end tests."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any

from fastapi.testclient import TestClient

from guard_contracts.demo_fleet import demo_device_token, demo_supervisor_token

SUPERVISOR_TOKEN = "test-supervisor-token"
DEVICE_PREFIX = "test-device"
START = datetime(2026, 10, 13, 13, 0, tzinfo=UTC)
SEVERITY = {
    "microsleep": "critical",
    "head_nod": "critical",
    "no_stop_zone_stop": "critical",
    "harsh_braking": "info",
    "slow_blinks": "info",
    "calibration_suspect": "info",
}


class Clock:
    def __init__(self) -> None:
        self.now = START

    def __call__(self) -> datetime:
        return self.now

    def advance(self, seconds: float) -> None:
        self.now += timedelta(seconds=seconds)


class Cab:
    """Builds wire events for one cab with increasing sequence numbers."""

    def __init__(self, device_id: str = "cab-ht101", truck_id: str = "HT-101", operator_id: str = "OP-001") -> None:
        self.device_id, self.truck_id, self.operator_id, self.sequence = device_id, truck_id, operator_id, 0

    def event(self, kind: str, event_type: str, at: datetime, episode: str = "ep-1", **extra: Any) -> dict[str, Any]:
        self.sequence += 1
        record = event_type == "record"
        event: dict[str, Any] = {
            "idempotency_key": f"{self.device_id}:{self.sequence:08d}",
            "device_id": self.device_id,
            "truck_id": self.truck_id,
            "operator_id": self.operator_id,
            "sequence": self.sequence,
            "type": event_type,
            "kind": kind,
            "severity": SEVERITY.get(kind, "warning"),
            "episode_id": None if record else f"{self.device_id}:{episode}",
            "occurrences": 1,
            "causes": [] if record else [kind],
            "occurred_at": at.isoformat(),
            "metrics": {"closed_s": 0.53},
            "config_version": 1,
            "agent_version": "0.1.0",
            "zone_id": "ramp-r1",
            "position": {
                "lat": -0.649,
                "lon": 117.305,
                "x": 700.0,
                "y": 380.0,
                "accuracy_m": 3.0,
                "speed_kmh": 24.0,
                "heading_deg": 60.0,
            },
        }
        event.update(extra)
        return event

    def heartbeat(self, at: datetime, state: str = "normal", config_version: int = 1) -> dict[str, Any]:
        return {
            "device_id": self.device_id,
            "truck_id": self.truck_id,
            "operator_id": self.operator_id,
            "sent_at": at.isoformat(),
            "state": state,
            "calibration": "calibrated",
            "face_visible": True,
            "position": {
                "lat": -0.649,
                "lon": 117.305,
                "x": 700.0,
                "y": 380.0,
                "accuracy_m": 3.0,
                "speed_kmh": 24.0,
                "heading_deg": 60.0,
            },
            "zone_id": "ramp-r1",
            "perclos": 0.04,
            "outbox_depth": 0,
            "oldest_pending_s": None,
            "config_version": config_version,
            "agent_version": "0.1.0",
            "uptime_s": 120.0,
        }


class Api:
    def __init__(self, client: TestClient, clock: Clock) -> None:
        self.client, self.clock = client, clock

    @staticmethod
    def supervisor(index: int = 0) -> dict[str, str]:
        return {"Authorization": f"Bearer {demo_supervisor_token(SUPERVISOR_TOKEN, index)}"}

    @staticmethod
    def device(device_id: str = "cab-ht101") -> dict[str, str]:
        return {"Authorization": f"Bearer {demo_device_token(DEVICE_PREFIX, device_id)}"}

    def send(self, events: list[dict[str, Any]], device_id: str = "cab-ht101") -> list[dict[str, Any]]:
        response = self.client.post("/api/v1/ingest/events", json={"events": events}, headers=self.device(device_id))
        assert response.status_code == 200, response.text
        results: list[dict[str, Any]] = response.json()["results"]
        return results

    def get(self, path: str, **params: Any) -> Any:
        response = self.client.get(path, params=params, headers=self.supervisor())
        assert response.status_code == 200, response.text
        return response.json()

    def queue(self) -> list[dict[str, Any]]:
        alerts: list[dict[str, Any]] = self.get("/api/v1/alerts")
        return alerts

    def acknowledge(self, alert_id: int, action: str = "radio_call", note: str | None = None, index: int = 0) -> Any:
        return self.client.post(
            f"/api/v1/alerts/{alert_id}/acknowledge",
            json={"action": action, "note": note},
            headers=self.supervisor(index),
        )
