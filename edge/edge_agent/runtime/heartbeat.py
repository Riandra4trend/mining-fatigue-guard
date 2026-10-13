"""The heartbeat a cab sends every few seconds: its state, where it is, the outbox backlog and the versions it runs.

Only the latest heartbeat matters, so it never goes through the outbox: a missed one is simply replaced by the next.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from guard_contracts.config import EdgeConfig
from guard_contracts.enums import CalibrationStatus, OperatorState
from guard_contracts.events import Heartbeat, Position
from guard_contracts.version import app_version

from ..delivery.outbox import Outbox
from ..fatigue.monitor import FatigueTick
from .events import Identity


@dataclass(frozen=True, slots=True)
class HeartbeatInputs:
    state: OperatorState
    calibration: CalibrationStatus
    position: Position | None
    zone_id: str | None
    uptime_s: float


def build_heartbeat(
    identity: Identity,
    config: EdgeConfig,
    outbox: Outbox,
    tick: FatigueTick | None,
    inputs: HeartbeatInputs,
    sent_at: datetime,
) -> Heartbeat:
    return Heartbeat(
        device_id=identity.device_id,
        truck_id=identity.truck_id,
        operator_id=identity.operator_id,
        sent_at=sent_at,
        state=inputs.state,
        calibration=inputs.calibration,
        face_visible=bool(tick is not None and tick.face),
        position=inputs.position,
        zone_id=inputs.zone_id,
        perclos=None if tick is None or tick.perclos is None else round(tick.perclos, 3),
        outbox_depth=outbox.depth(),
        oldest_pending_s=outbox.oldest_pending_age(),
        config_version=config.version,
        agent_version=app_version(),
        uptime_s=round(inputs.uptime_s, 1),
    )
