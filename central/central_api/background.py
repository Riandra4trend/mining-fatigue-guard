"""Background work in the central process: the retention pass every hour, and shelf expiry every few seconds.

Shelf expiry is already exact at read time (a shelf whose time has run out simply stops hiding its alerts); the
check here only pushes that change to the dashboards, so an alarm comes back on screen without a refresh.
"""

from __future__ import annotations

import asyncio
import contextlib
import logging
from collections.abc import AsyncIterator, Callable
from contextlib import asynccontextmanager
from datetime import datetime
from typing import Any

from fastapi import FastAPI
from starlette.concurrency import run_in_threadpool

from .api.shelving import shelf_messages
from .db import transaction
from .hub import Hub
from .services.retention import purge
from .services.shelving import expired_unannounced
from .settings import CentralSettings

log = logging.getLogger(__name__)

PURGE_EVERY_S = 3600.0
SHELF_CHECK_S = 5.0


def retention_pass(app: FastAPI) -> None:
    settings: CentralSettings = app.state.settings
    clock: Callable[[], datetime] = app.state.clock
    with transaction(app.state.sessions) as session:
        report = purge(session, clock(), settings.snapshot_retention_days, settings.event_retention_days)
    log.info(
        "retention pass",
        extra={
            "snapshots_removed": report.snapshots_removed,
            "events_deleted": report.events_deleted,
            "alerts_deleted": report.alerts_deleted,
        },
    )


def expired_shelf_messages(app: FastAPI) -> list[dict[str, Any]]:
    """Live messages for every shelf that ran out since the last check; each expiry is announced once."""
    clock: Callable[[], datetime] = app.state.clock
    moment = clock()
    messages: list[dict[str, Any]] = []
    with transaction(app.state.sessions) as session:
        for shelf in expired_unannounced(session, moment):
            messages += shelf_messages(session, shelf, moment)[1]
            log.info("shelf expired", extra={"shelf_id": shelf.id, "truck_id": shelf.truck_id, "kind": shelf.kind})
    return messages


async def _retention_loop(app: FastAPI) -> None:
    while True:
        await run_in_threadpool(retention_pass, app)
        await asyncio.sleep(PURGE_EVERY_S)


async def _shelf_loop(app: FastAPI) -> None:
    hub: Hub = app.state.hub
    while True:
        await asyncio.sleep(SHELF_CHECK_S)
        for message in await run_in_threadpool(expired_shelf_messages, app):
            hub.publish(message)


@asynccontextmanager
async def background(app: FastAPI, enabled: bool) -> AsyncIterator[None]:
    tasks = [asyncio.create_task(loop(app)) for loop in (_retention_loop, _shelf_loop)] if enabled else []
    try:
        yield
    finally:
        for task in tasks:
            task.cancel()
        for task in tasks:
            with contextlib.suppress(asyncio.CancelledError):
                await task
