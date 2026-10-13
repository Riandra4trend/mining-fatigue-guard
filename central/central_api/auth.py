"""Bearer tokens for cab devices and for supervisors. Only SHA-256 hashes are stored, never a token.

Prototype scope: one token per device and per supervisor, issued by the seed command. A site would put supervisors
behind its identity provider; the hash lookup is the seam where that would plug in.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from typing import Annotated

from fastapi import Depends, Request
from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from .errors import UnauthenticatedError
from .models import Device, Supervisor

BEARER = "bearer"


def token_hash(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


@dataclass(frozen=True, slots=True)
class DeviceIdentity:
    device_id: str
    truck_id: str


@dataclass(frozen=True, slots=True)
class SupervisorIdentity:
    supervisor_id: str
    display_name: str


def bearer_token(request: Request) -> str | None:
    scheme, _, token = request.headers.get("Authorization", "").partition(" ")
    return token.strip() or None if scheme.lower() == BEARER else None


def device_for_token(sessions: sessionmaker[Session], token: str | None) -> DeviceIdentity | None:
    if not token:
        return None
    with sessions() as session:
        device = session.scalar(select(Device).where(Device.token_sha256 == token_hash(token), Device.active))
        return None if device is None else DeviceIdentity(device.id, device.truck_id)


def supervisor_for_token(sessions: sessionmaker[Session], token: str | None) -> SupervisorIdentity | None:
    if not token:
        return None
    with sessions() as session:
        supervisor = session.scalar(select(Supervisor).where(Supervisor.token_sha256 == token_hash(token)))
        return None if supervisor is None else SupervisorIdentity(supervisor.id, supervisor.display_name)


def require_device(request: Request) -> DeviceIdentity:
    identity = device_for_token(request.app.state.sessions, bearer_token(request))
    if identity is None:
        raise UnauthenticatedError()
    return identity


def require_supervisor(request: Request) -> SupervisorIdentity:
    identity = supervisor_for_token(request.app.state.sessions, bearer_token(request))
    if identity is None:
        raise UnauthenticatedError()
    return identity


DeviceAuth = Annotated[DeviceIdentity, Depends(require_device)]
SupervisorAuth = Annotated[SupervisorIdentity, Depends(require_supervisor)]
