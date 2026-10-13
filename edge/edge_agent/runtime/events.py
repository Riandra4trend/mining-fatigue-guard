"""Builds wire events from episodes and records and commits them to the outbox in one place."""

from __future__ import annotations

import logging
import uuid
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timedelta

from guard_contracts.catalog import spec
from guard_contracts.enums import SEVERITY_RANK, EventKind, EventType
from guard_contracts.events import EdgeEvent, Position, SignalTrace, Snapshot
from guard_contracts.version import app_version

from ..alarm.episodes import EpisodeEvent
from ..delivery.outbox import Outbox

log = logging.getLogger(__name__)


def random_hex() -> str:
    return uuid.uuid4().hex


@dataclass(frozen=True, slots=True)
class Identity:
    device_id: str
    truck_id: str
    operator_id: str | None


@dataclass(frozen=True, slots=True)
class EventContext:
    position: Position | None = None
    zone_id: str | None = None
    metrics: dict[str, float] | None = None
    trace: SignalTrace | None = None
    snapshot: Snapshot | None = None


class EventFactory:
    def __init__(
        self,
        identity: Identity,
        outbox: Outbox,
        wall_origin: datetime,
        config_version: Callable[[], int],
        new_hex: Callable[[], str] = random_hex,
        on_event: Callable[[EdgeEvent], None] | None = None,
    ) -> None:
        self.identity = identity
        self._outbox = outbox
        self._origin = wall_origin
        self._config_version = config_version
        self._new_hex = new_hex
        self._on_event = on_event

    def episode_id(self) -> str:
        return f"{self.identity.device_id}:ep:{self._new_hex()[:12]}"

    def wall(self, t: float) -> datetime:
        return self._origin + timedelta(seconds=t)

    def _commit(self, event: EdgeEvent) -> EdgeEvent:
        priority = SEVERITY_RANK[event.severity]
        self._outbox.enqueue(event.idempotency_key, priority, event.model_dump(mode="json"))
        log.info(
            "event queued",
            extra={
                "kind": event.kind.value,
                "type": event.type.value,
                "episode_id": event.episode_id,
                "sequence": event.sequence,
            },
        )
        if self._on_event is not None:
            self._on_event(event)
        return event

    def _base(self, t: float, event_type: EventType, kind: EventKind, context: EventContext) -> dict[str, object]:
        return {
            "idempotency_key": f"{self.identity.device_id}:{self._new_hex()}",
            "device_id": self.identity.device_id,
            "truck_id": self.identity.truck_id,
            "operator_id": self.identity.operator_id,
            "sequence": self._outbox.next_sequence(),
            "type": event_type,
            "kind": kind,
            "severity": spec(kind).severity,
            "occurred_at": self.wall(t),
            "position": context.position,
            "zone_id": context.zone_id,
            "metrics": context.metrics or {},
            "trace": context.trace,
            "snapshot": context.snapshot,
            "config_version": self._config_version(),
            "agent_version": app_version(),
        }

    def episode(self, episode: EpisodeEvent, context: EventContext) -> EdgeEvent:
        fields = self._base(episode.t, episode.type, episode.kind, context)
        fields.update(episode_id=episode.episode_id, occurrences=episode.occurrences, causes=list(episode.causes))
        return self._commit(EdgeEvent.model_validate(fields))

    def record(self, t: float, kind: EventKind, context: EventContext) -> EdgeEvent:
        return self._commit(EdgeEvent.model_validate(self._base(t, EventType.RECORD, kind, context)))
