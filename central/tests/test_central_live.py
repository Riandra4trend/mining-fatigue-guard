"""WebSocket push: the first message authenticates, then alerts, trucks and acknowledgements arrive live."""

from __future__ import annotations

from datetime import timedelta

import pytest
from central_support import START, SUPERVISOR_TOKEN, Api, Cab
from starlette.websockets import WebSocketDisconnect


def test_a_dashboard_without_a_valid_token_is_closed(api: Api) -> None:
    with api.client.websocket_connect("/api/v1/ws") as socket:
        socket.send_json({"type": "auth", "token": "wrong"})
        assert socket.receive_json()["code"] == "unauthenticated"
        with pytest.raises(WebSocketDisconnect) as closed:
            socket.receive_json()
    assert closed.value.code == 4401


def test_alerts_trucks_and_acknowledgements_are_pushed_to_connected_dashboards(api: Api, cab: Cab) -> None:
    with api.client.websocket_connect("/api/v1/ws") as socket:
        socket.send_json({"type": "auth", "token": SUPERVISOR_TOKEN})
        ready = socket.receive_json()
        assert (ready["type"], ready["supervisor"]) == ("ready", "Ana W.")

        api.send([cab.event("microsleep", "episode_opened", START)])
        pushed = socket.receive_json()
        assert pushed["type"] == "alert.upserted"
        assert (pushed["alert"]["truck_id"], pushed["alert"]["state"]) == ("HT-101", "active_unacknowledged")

        beat = cab.heartbeat(START + timedelta(seconds=1), state="alarm")
        api.client.post("/api/v1/ingest/heartbeat", json=beat, headers=api.device())
        truck = socket.receive_json()
        assert (truck["type"], truck["truck"]["state"]) == ("truck.updated", "alarm")

        api.acknowledge(pushed["alert"]["id"], "radio_call")
        acknowledged = socket.receive_json()
        assert (acknowledged["type"], acknowledged["alert"]["acknowledged_by"]) == ("alert.upserted", "Ana W.")

        api.send([cab.event("harsh_braking", "record", START + timedelta(seconds=5))])
        record = socket.receive_json()
        assert (record["type"], record["event"]["kind"]) == ("event.recorded", "harsh_braking")


def test_a_threshold_change_is_announced(api: Api) -> None:
    current = api.get("/api/v1/config")["document"]
    current["fatigue"]["microsleep_s"] = 0.8
    with api.client.websocket_connect("/api/v1/ws") as socket:
        socket.send_json({"type": "auth", "token": SUPERVISOR_TOKEN})
        socket.receive_json()
        response = api.client.put("/api/v1/config", json=current, headers=api.supervisor())
        assert response.status_code == 200
        message = socket.receive_json()
    assert (message["type"], message["config"]["version"]) == ("config.updated", 2)
