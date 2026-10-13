"""A stand-in for the control room during the demo: acknowledges alerts after a plausible delay, and shelves the
nuisance alarms of a truck whose camera has come loose.

It works through the real API with a supervisor token, exactly as the dashboard does. Its delays, actions and notes
are invented for the demo, so the acknowledgement figures in a demo report describe this script, not a real control
room.
"""

from __future__ import annotations

import logging
import random
from datetime import datetime
from typing import Any

import httpx

from guard_contracts.enums import AckAction, EventKind

from .clock import SimClock

log = logging.getLogger(__name__)

HTTP_OK = 200
NOTE_SHARE = 0.7
SHELVE_MINUTES = 240
SHELVE_REASON = "Camera bracket loose, the lens keeps losing the operator. Workshop booked at shift change"
SHELVE_KINDS = frozenset({EventKind.FACE_NOT_VISIBLE.value})
DEFAULT_RESPONSE = [(AckAction.RADIO_CALL, "Operator answered on channel 3")]

RESPONSES: dict[str, list[tuple[AckAction, str]]] = {
    EventKind.MICROSLEEP.value: [
        (AckAction.STOP_TRUCK, "Truck parked at the next safe bay, operator resting 20 min"),
        (AckAction.RADIO_CALL, "Operator answered on channel 3, break at the crusher queue"),
        (AckAction.OPERATOR_SWAP, "Relief operator from Crew B taking over at the dump"),
    ],
    EventKind.HEAD_NOD.value: [
        (AckAction.STOP_TRUCK, "Stopped at Simpang 3, light vehicle sent"),
        (AckAction.OPERATOR_SWAP, "Swap planned at the crusher queue"),
    ],
    EventKind.PERCLOS_HIGH.value: [
        (AckAction.OPERATOR_SWAP, "Swap planned at the next loading"),
        (AckAction.RADIO_CALL, "Operator says he is tired, break at the next loading"),
    ],
    EventKind.EYES_OFF_ROAD.value: [
        (AckAction.RADIO_CALL, "Operator was checking the tyre pressure display"),
        (AckAction.FALSE_ALARM, "Mirror check while reversing at the dump"),
    ],
    EventKind.PHONE_USE.value: [
        (AckAction.RADIO_CALL, "Operator told to put the phone away"),
        (AckAction.STOP_TRUCK, "Second time this shift, truck stopped for a talk"),
    ],
    EventKind.OVERSPEED.value: [(AckAction.RADIO_CALL, "Reminded the operator of the zone limit")],
    EventKind.NO_STOP_ZONE_STOP.value: [
        (AckAction.RADIO_CALL, "Operator waiting for the loader to clear, told to move on"),
    ],
}


class Responder:
    def __init__(
        self, client: httpx.Client, token: str, clock: SimClock, delay_s: tuple[float, float], seed: int
    ) -> None:
        self._client = client
        self._headers = {"Authorization": f"Bearer {token}"}
        self._clock = clock
        self._delay = delay_s
        self._seed = seed
        self.acknowledged = 0
        self.shelved = 0

    def set_delay(self, delay_s: tuple[float, float]) -> None:
        self._delay = delay_s

    def _due(self, alert_id: int, opened_at: datetime) -> bool:
        wait = random.Random(self._seed * 7919 + alert_id).uniform(*self._delay)
        return (self._clock.now() - opened_at).total_seconds() >= wait

    def _shelve(self, alert: dict[str, Any]) -> None:
        response = self._client.post(
            f"/api/v1/alerts/{alert['id']}/shelve",
            headers=self._headers,
            json={"minutes": SHELVE_MINUTES, "reason": SHELVE_REASON},
        )
        self.shelved += int(response.status_code == HTTP_OK)

    def _acknowledge(self, alert: dict[str, Any]) -> None:
        rng = random.Random(self._seed + alert["id"])
        action, note = rng.choice(RESPONSES.get(alert["kind"], DEFAULT_RESPONSE))
        keep_note = action == AckAction.FALSE_ALARM or rng.random() < NOTE_SHARE
        response = self._client.post(
            f"/api/v1/alerts/{alert['id']}/acknowledge",
            headers=self._headers,
            json={"action": action.value, "note": note if keep_note else None},
        )
        self.acknowledged += int(response.status_code == HTTP_OK)

    def tick(self) -> None:
        try:
            alerts = self._client.get("/api/v1/alerts", headers=self._headers).json()
        except (httpx.HTTPError, ValueError):
            log.debug("responder could not read the queue", exc_info=True)
            return
        for alert in alerts:
            if alert["acknowledged_at"] is not None or not self._due(
                alert["id"], datetime.fromisoformat(alert["opened_at"])
            ):
                continue
            if alert["kind"] in SHELVE_KINDS and alert["shelvable"]:
                self._shelve(alert)
            else:
                self._acknowledge(alert)
