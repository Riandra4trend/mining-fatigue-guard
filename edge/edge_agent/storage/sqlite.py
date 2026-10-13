"""SQLite connections for the cab: write-ahead logging and full sync, because a truck can lose power at any time."""

from __future__ import annotations

import sqlite3
from pathlib import Path

MEMORY = ":memory:"
BUSY_TIMEOUT_MS = 5000


def connect(path: Path | str) -> sqlite3.Connection:
    """An autocommit connection; callers open explicit ``BEGIN IMMEDIATE`` transactions when they need one."""
    target = str(path)
    if target != MEMORY:
        Path(target).parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(target, timeout=BUSY_TIMEOUT_MS / 1000, isolation_level=None, check_same_thread=False)
    if target != MEMORY:
        connection.execute("PRAGMA journal_mode=WAL")
    connection.execute("PRAGMA synchronous=FULL")
    connection.execute(f"PRAGMA busy_timeout={BUSY_TIMEOUT_MS}")
    return connection
