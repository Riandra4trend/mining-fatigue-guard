"""Wires one cab's pipeline: outbox, baseline store, event factory, alarm output and the optional object detector."""

from __future__ import annotations

import random
import sqlite3
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime

from guard_contracts.config import EdgeConfig
from guard_contracts.events import EdgeEvent

from ..alarm.output import AlarmOutput
from ..delivery.outbox import Outbox
from ..landmarks.types import LandmarkProvider, ObjectDetector
from ..storage.baselines import BaselineStore
from .events import EventFactory, Identity, random_hex
from .pipeline import EdgePipeline


@dataclass(frozen=True, slots=True)
class Wiring:
    clock: Callable[[], float] = time.time
    rng: random.Random = field(default_factory=random.Random)
    new_hex: Callable[[], str] = random_hex
    on_event: Callable[[EdgeEvent], None] | None = None
    detector: ObjectDetector | None = None


def assemble(
    identity: Identity,
    config: EdgeConfig,
    provider: LandmarkProvider,
    connection: sqlite3.Connection,
    alarm: AlarmOutput,
    wall_origin: datetime,
    wiring: Wiring | None = None,
) -> EdgePipeline:
    wiring = wiring if wiring is not None else Wiring()
    outbox = Outbox(connection, clock=wiring.clock, rng=wiring.rng)
    holder: list[EdgePipeline] = []
    events = EventFactory(
        identity,
        outbox,
        wall_origin,
        lambda: holder[0].config.version if holder else config.version,
        new_hex=wiring.new_hex,
        on_event=wiring.on_event,
    )
    pipeline = EdgePipeline(
        identity, config, provider, outbox, BaselineStore(connection), alarm, events, detector=wiring.detector
    )
    holder.append(pipeline)
    return pipeline
