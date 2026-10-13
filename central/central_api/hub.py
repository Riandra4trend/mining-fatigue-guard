"""Fan-out of live updates to connected dashboards over WebSockets.

Each dashboard gets a bounded queue. A dashboard that stops reading is dropped rather than buffered without limit;
it reconnects and refetches, which costs one request instead of the server's memory.
"""

from __future__ import annotations

import asyncio
from typing import Any

QUEUE_SIZE = 500


class Hub:
    def __init__(self, queue_size: int = QUEUE_SIZE) -> None:
        self._size = queue_size
        self._clients: set[asyncio.Queue[dict[str, Any]]] = set()
        self._dropped: set[asyncio.Queue[dict[str, Any]]] = set()

    def connect(self) -> asyncio.Queue[dict[str, Any]]:
        queue: asyncio.Queue[dict[str, Any]] = asyncio.Queue(maxsize=self._size)
        self._clients.add(queue)
        return queue

    def disconnect(self, queue: asyncio.Queue[dict[str, Any]]) -> None:
        self._clients.discard(queue)
        self._dropped.discard(queue)

    def dropped(self, queue: asyncio.Queue[dict[str, Any]]) -> bool:
        return queue in self._dropped

    def publish(self, message: dict[str, Any]) -> None:
        for queue in list(self._clients):
            try:
                queue.put_nowait(message)
            except asyncio.QueueFull:
                self._clients.discard(queue)
                self._dropped.add(queue)

    @property
    def connections(self) -> int:
        return len(self._clients)
