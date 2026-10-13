"""Delivers outbox batches, heartbeats and configuration polls over HTTP with the device token.

Only a definite answer from the central API settles an event: ``accepted`` or ``duplicate`` marks it delivered,
``rejected`` dead-letters it (kept on the cab for inspection, never retried in a loop). A timeout, a dropped
connection, a 5xx, a 408 or a 429 keeps the whole batch for a later retry with backoff, as does a 401, because a
provisioning mistake must not cost events.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass

import httpx
from pydantic import ValidationError

from guard_contracts.config import EdgeConfig
from guard_contracts.events import MAX_BATCH, Heartbeat, IngestResponse, IngestStatus
from guard_contracts.log_throttle import ThrottledLogger

from .outbox import Outbox

log = logging.getLogger(__name__)
throttled = ThrottledLogger(log)

EVENTS_PATH = "/api/v1/ingest/events"
HEARTBEAT_PATH = "/api/v1/ingest/heartbeat"
CONFIG_PATH = "/api/v1/edge/config"
HTTP_OK = 200
HTTP_NOT_MODIFIED = 304
RETRY_STATUSES = frozenset({401, 403, 408, 429})
SHRINK_STATUSES = frozenset({400, 413, 422})


@dataclass(frozen=True, slots=True)
class DeliveryReport:
    sent: int = 0
    delivered: int = 0
    rejected: int = 0
    retried: int = 0


class Uplink:
    def __init__(self, client: httpx.Client, outbox: Outbox, token: str, timeout_s: float = 5.0) -> None:
        self._client = client
        self._outbox = outbox
        self._headers = {"Authorization": f"Bearer {token}"}
        self._timeout = timeout_s
        self._batch = MAX_BATCH

    def deliver_once(self) -> DeliveryReport:
        items = self._outbox.due(self._batch)
        if not items:
            return DeliveryReport()
        keys = [item.key for item in items]
        try:
            response = self._client.post(
                EVENTS_PATH,
                json={"events": [item.payload for item in items]},
                headers=self._headers,
                timeout=self._timeout,
            )
        except httpx.HTTPError as exc:
            self._outbox.mark_retry(keys, f"network: {type(exc).__name__}")
            throttled.log(
                logging.WARNING,
                "deliver",
                "central unreachable, events kept in the outbox",
                pending=self._outbox.depth(),
                error=type(exc).__name__,
            )
            return DeliveryReport(sent=len(items), retried=len(items))
        throttled.reset("deliver")
        if response.status_code == HTTP_OK:
            return self._settle(keys, response)
        if response.status_code in SHRINK_STATUSES and len(items) > 1:
            self._batch = max(1, len(items) // 2)
        elif response.status_code in SHRINK_STATUSES:
            self._outbox.mark_dead(keys, f"http {response.status_code}")
            log.error("event refused by central", extra={"status": response.status_code})
            return DeliveryReport(sent=1, rejected=1)
        level = logging.ERROR if response.status_code in RETRY_STATUSES else logging.WARNING
        throttled.log(
            level, f"http-{response.status_code}", "delivery refused, will retry", status=response.status_code
        )
        self._outbox.mark_retry(keys, f"http {response.status_code}")
        return DeliveryReport(sent=len(items), retried=len(items))

    def _settle(self, keys: list[str], response: httpx.Response) -> DeliveryReport:
        try:
            results = IngestResponse.model_validate(response.json()).results
        except (ValueError, ValidationError):
            self._outbox.mark_retry(keys, "invalid response")
            return DeliveryReport(sent=len(keys), retried=len(keys))
        settled = {result.idempotency_key: result for result in results if result.idempotency_key}
        delivered = [key for key in keys if key in settled and settled[key].status != IngestStatus.REJECTED]
        rejected = [key for key in keys if key in settled and settled[key].status == IngestStatus.REJECTED]
        missing = [key for key in keys if key not in settled]
        self._outbox.mark_delivered(delivered)
        for key in rejected:
            self._outbox.mark_dead([key], settled[key].code or "rejected")
            log.error("event rejected by central", extra={"idempotency_key": key, "code": settled[key].code})
        if missing:
            self._outbox.mark_retry(missing, "no result")
        self._batch = MAX_BATCH
        return DeliveryReport(sent=len(keys), delivered=len(delivered), rejected=len(rejected), retried=len(missing))

    def prune_delivered(self, older_than_s: float) -> int:
        """Deletes events the central API confirmed more than ``older_than_s`` ago; pending ones are never touched."""
        return self._outbox.prune_delivered(older_than_s)

    def send_heartbeat(self, heartbeat: Heartbeat) -> bool:
        try:
            response = self._client.post(
                HEARTBEAT_PATH, json=heartbeat.model_dump(mode="json"), headers=self._headers, timeout=self._timeout
            )
        except httpx.HTTPError as exc:
            throttled.log(logging.INFO, "heartbeat", "heartbeat not sent", error=type(exc).__name__)
            return False
        return response.status_code == HTTP_OK

    def fetch_config(self, current_version: int) -> EdgeConfig | None:
        """The newer configuration, or ``None`` when the cab already runs the latest one or central is unreachable."""
        headers = {**self._headers, "If-None-Match": f'"{current_version}"'}
        try:
            response = self._client.get(CONFIG_PATH, headers=headers, timeout=self._timeout)
        except httpx.HTTPError as exc:
            throttled.log(logging.INFO, "config", "configuration poll failed", error=type(exc).__name__)
            return None
        if response.status_code != HTTP_OK:
            return None
        try:
            return EdgeConfig.model_validate(response.json())
        except (ValueError, ValidationError):
            log.error("configuration from central is invalid, keeping the current one", exc_info=True)
            return None
