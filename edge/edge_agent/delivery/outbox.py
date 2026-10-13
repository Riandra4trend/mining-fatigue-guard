"""Store-and-forward outbox in SQLite, because pit connectivity drops for minutes at a time.

Every event is committed here before any attempt to send it, with an idempotency key that is reused on every retry,
so the central API can store it exactly once. Failed sends wait with exponential backoff and jitter, so a fleet that
reconnects at the same moment does not retry in lockstep. Critical events are delivered first after a gap, and the
queue survives a restart of the agent or a power cut (write-ahead log, full sync).
"""

from __future__ import annotations

import json
import random
import sqlite3
import time
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from enum import StrEnum
from typing import Any

SCHEMA = (
    """
    CREATE TABLE IF NOT EXISTS outbox (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        idempotency_key TEXT NOT NULL UNIQUE,
        priority INTEGER NOT NULL,
        payload TEXT NOT NULL,
        created_at REAL NOT NULL,
        attempts INTEGER NOT NULL DEFAULT 0,
        next_attempt_at REAL NOT NULL,
        status TEXT NOT NULL DEFAULT 'pending',
        last_error TEXT,
        delivered_at REAL
    )
    """,
    "CREATE INDEX IF NOT EXISTS outbox_due ON outbox (status, priority DESC, id)",
    "CREATE TABLE IF NOT EXISTS counters (name TEXT PRIMARY KEY, value INTEGER NOT NULL)",
)
SEQUENCE_COUNTER = "event_sequence"


class OutboxStatus(StrEnum):
    PENDING = "pending"
    DELIVERED = "delivered"
    DEAD = "dead"


@dataclass(frozen=True, slots=True)
class Backoff:
    base_s: float = 1.0
    cap_s: float = 300.0

    def delay(self, attempts: int, rng: random.Random) -> float:
        """Equal jitter: half the exponential step is fixed, half random, so a retry is never immediate."""
        ceiling = min(self.cap_s, self.base_s * 2.0 ** max(0, attempts - 1))
        return ceiling / 2.0 + rng.uniform(0.0, ceiling / 2.0)


@dataclass(frozen=True, slots=True)
class OutboxItem:
    key: str
    priority: int
    payload: dict[str, Any]
    attempts: int


class Outbox:
    def __init__(
        self,
        connection: sqlite3.Connection,
        clock: Callable[[], float] = time.time,
        rng: random.Random | None = None,
        backoff: Backoff | None = None,
    ) -> None:
        self._db = connection
        self._clock = clock
        self._rng = rng if rng is not None else random.Random()
        self._backoff = backoff if backoff is not None else Backoff()
        for statement in SCHEMA:
            self._db.execute(statement)

    def next_sequence(self) -> int:
        self._db.execute("BEGIN IMMEDIATE")
        try:
            row = self._db.execute("SELECT value FROM counters WHERE name = ?", (SEQUENCE_COUNTER,)).fetchone()
            value = 0 if row is None else int(row[0]) + 1
            self._db.execute(
                "INSERT INTO counters (name, value) VALUES (?, ?) "
                "ON CONFLICT(name) DO UPDATE SET value = excluded.value",
                (SEQUENCE_COUNTER, value),
            )
            self._db.execute("COMMIT")
        except sqlite3.Error:
            self._db.execute("ROLLBACK")
            raise
        return value

    def enqueue(self, key: str, priority: int, payload: dict[str, Any]) -> bool:
        """Commits the event; returns ``False`` when an event with this key is already queued (a no-op)."""
        now = self._clock()
        cursor = self._db.execute(
            "INSERT OR IGNORE INTO outbox (idempotency_key, priority, payload, created_at, next_attempt_at) "
            "VALUES (?, ?, ?, ?, ?)",
            (key, priority, json.dumps(payload, separators=(",", ":")), now, now),
        )
        return cursor.rowcount == 1

    def due(self, limit: int) -> list[OutboxItem]:
        rows = self._db.execute(
            "SELECT idempotency_key, priority, payload, attempts FROM outbox "
            "WHERE status = ? AND next_attempt_at <= ? ORDER BY priority DESC, id LIMIT ?",
            (OutboxStatus.PENDING.value, self._clock(), limit),
        ).fetchall()
        return [OutboxItem(row[0], int(row[1]), json.loads(row[2]), int(row[3])) for row in rows]

    def mark_delivered(self, keys: Sequence[str]) -> None:
        now = self._clock()
        self._db.executemany(
            "UPDATE outbox SET status = ?, delivered_at = ?, last_error = NULL WHERE idempotency_key = ?",
            [(OutboxStatus.DELIVERED.value, now, key) for key in keys],
        )

    def mark_retry(self, keys: Sequence[str], error: str) -> None:
        now = self._clock()
        for key in keys:
            row = self._db.execute("SELECT attempts FROM outbox WHERE idempotency_key = ?", (key,)).fetchone()
            if row is None:
                continue
            attempts = int(row[0]) + 1
            self._db.execute(
                "UPDATE outbox SET attempts = ?, next_attempt_at = ?, last_error = ? WHERE idempotency_key = ?",
                (attempts, now + self._backoff.delay(attempts, self._rng), error[:200], key),
            )

    def mark_dead(self, keys: Sequence[str], error: str) -> None:
        self._db.executemany(
            "UPDATE outbox SET status = ?, last_error = ? WHERE idempotency_key = ?",
            [(OutboxStatus.DEAD.value, error[:200], key) for key in keys],
        )

    def depth(self) -> int:
        row = self._db.execute("SELECT COUNT(*) FROM outbox WHERE status = ?", (OutboxStatus.PENDING.value,)).fetchone()
        return int(row[0])

    def oldest_pending_age(self) -> float | None:
        row = self._db.execute(
            "SELECT MIN(created_at) FROM outbox WHERE status = ?", (OutboxStatus.PENDING.value,)
        ).fetchone()
        return None if row is None or row[0] is None else max(0.0, self._clock() - float(row[0]))

    def status_of(self, key: str) -> OutboxStatus | None:
        row = self._db.execute("SELECT status FROM outbox WHERE idempotency_key = ?", (key,)).fetchone()
        return None if row is None else OutboxStatus(row[0])

    def prune_delivered(self, older_than_s: float) -> int:
        cursor = self._db.execute(
            "DELETE FROM outbox WHERE status = ? AND delivered_at < ?",
            (OutboxStatus.DELIVERED.value, self._clock() - older_than_s),
        )
        return cursor.rowcount
