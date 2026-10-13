"""Live updates for dashboards. The token travels in the first message, not the URL, so it stays out of access logs."""

from __future__ import annotations

import asyncio
import logging
from typing import Any

from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from starlette.concurrency import run_in_threadpool

from guard_contracts.version import app_version

from ..auth import supervisor_for_token
from ..hub import Hub
from ..messages import ERROR_MESSAGE, ErrorCode
from .deps import LiveType

log = logging.getLogger(__name__)
router = APIRouter()

AUTH_TIMEOUT_S = 5.0
PING_S = 20.0
CLOSE_UNAUTHENTICATED = 4401
CLOSE_TRY_AGAIN = 1013
AUTH_TYPE = "auth"
DISCONNECT = "websocket.disconnect"


async def _authenticate(websocket: WebSocket) -> str | None:
    """The supervisor's name, or None for a missing, malformed or refused first message.

    A dashboard that leaves before signing in raises ``WebSocketDisconnect``: there is nobody left to answer.
    """
    try:
        first: Any = await asyncio.wait_for(websocket.receive_json(), timeout=AUTH_TIMEOUT_S)
    except (TimeoutError, ValueError, KeyError):
        return None
    if not isinstance(first, dict) or first.get("type") != AUTH_TYPE:
        return None
    token = first.get("token")
    who = await run_in_threadpool(
        supervisor_for_token, websocket.app.state.sessions, token if isinstance(token, str) else None
    )
    return None if who is None else who.display_name


async def _refuse(websocket: WebSocket) -> None:
    error = {
        "type": "error",
        "code": ErrorCode.UNAUTHENTICATED.value,
        "message": ERROR_MESSAGE[ErrorCode.UNAUTHENTICATED],
    }
    await websocket.send_json(error)
    await websocket.close(code=CLOSE_UNAUTHENTICATED)


@router.websocket("/api/v1/ws")
async def live_updates(websocket: WebSocket) -> None:
    await websocket.accept()
    try:
        supervisor = await _authenticate(websocket)
        if supervisor is None:
            await _refuse(websocket)
            return
    except (WebSocketDisconnect, RuntimeError):
        log.info("dashboard left before signing in")
        return
    hub: Hub = websocket.app.state.hub
    queue = hub.connect()
    log.info("dashboard connected", extra={"connections": hub.connections})
    try:
        await websocket.send_json({"type": LiveType.READY.value, "version": app_version(), "supervisor": supervisor})
        await _pump(websocket, hub, queue)
    except (WebSocketDisconnect, RuntimeError):
        return
    finally:
        hub.disconnect(queue)
        log.info("dashboard disconnected", extra={"connections": hub.connections})


async def _closed(websocket: WebSocket) -> None:
    """Returns as soon as the dashboard goes away; anything it sends after signing in is ignored."""
    while (await websocket.receive())["type"] != DISCONNECT:
        continue


async def _pump(websocket: WebSocket, hub: Hub, queue: asyncio.Queue[dict[str, Any]]) -> None:
    """Forwards hub messages, pings when quiet, and stops at once when the dashboard disconnects."""
    closed = asyncio.create_task(_closed(websocket))
    try:
        while True:
            getter = asyncio.create_task(queue.get())
            await asyncio.wait({getter, closed}, timeout=PING_S, return_when=asyncio.FIRST_COMPLETED)
            if closed.done():
                getter.cancel()
                return
            if getter.done():
                message = getter.result()
            else:
                getter.cancel()
                message = {"type": LiveType.PING.value}
            if hub.dropped(queue):
                await websocket.close(code=CLOSE_TRY_AGAIN)
                return
            await websocket.send_json(message)
    finally:
        closed.cancel()
