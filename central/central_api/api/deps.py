"""Shared request plumbing: the session factory, the clock, settings, the site and the hub live on ``app.state``."""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime
from enum import StrEnum
from typing import Any

from fastapi import Request
from sqlalchemy.orm import Session, sessionmaker
from starlette.concurrency import run_in_threadpool

from guard_contracts.site import SiteLayout

from ..db import transaction
from ..hub import Hub
from ..settings import CentralSettings


class LiveType(StrEnum):
    READY = "ready"
    PING = "ping"
    ALERT = "alert.upserted"
    TRUCK = "truck.updated"
    EVENT = "event.recorded"
    CONFIG = "config.updated"
    SHELF = "shelf.updated"


def sessions(request: Request) -> sessionmaker[Session]:
    factory: sessionmaker[Session] = request.app.state.sessions
    return factory


def now(request: Request) -> datetime:
    clock: Callable[[], datetime] = request.app.state.clock
    return clock()


def settings(request: Request) -> CentralSettings:
    value: CentralSettings = request.app.state.settings
    return value


def site(request: Request) -> SiteLayout:
    value: SiteLayout = request.app.state.site
    return value


def hub(request: Request) -> Hub:
    value: Hub = request.app.state.hub
    return value


async def in_transaction[T](request: Request, work: Callable[[Session], T]) -> T:
    """Runs blocking database work in the thread pool inside one transaction."""

    def run() -> T:
        with transaction(sessions(request)) as session:
            return work(session)

    return await run_in_threadpool(run)


def live(kind: LiveType, key: str, payload: Any) -> dict[str, Any]:
    return {"type": kind.value, key: payload}
