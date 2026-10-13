"""The last trusted baseline per operator, kept on the cab so the next calibration can be checked against it."""

from __future__ import annotations

import sqlite3

from ..fatigue.calibration import OperatorBaseline

SCHEMA = """
CREATE TABLE IF NOT EXISTS baselines (
    operator_id TEXT PRIMARY KEY,
    open_ear REAL NOT NULL,
    closed_ear REAL NOT NULL,
    mar_closed REAL NOT NULL,
    pitch0 REAL NOT NULL,
    yaw0 REAL NOT NULL,
    samples INTEGER NOT NULL
)
"""


class BaselineStore:
    def __init__(self, connection: sqlite3.Connection) -> None:
        self._db = connection
        self._db.execute(SCHEMA)

    def get(self, operator_id: str) -> OperatorBaseline | None:
        row = self._db.execute(
            "SELECT open_ear, closed_ear, mar_closed, pitch0, yaw0, samples FROM baselines WHERE operator_id = ?",
            (operator_id,),
        ).fetchone()
        if row is None:
            return None
        return OperatorBaseline(operator_id, row[0], row[1], row[2], row[3], row[4], int(row[5]))

    def put(self, baseline: OperatorBaseline) -> None:
        self._db.execute(
            "INSERT INTO baselines (operator_id, open_ear, closed_ear, mar_closed, pitch0, yaw0, samples) "
            "VALUES (?, ?, ?, ?, ?, ?, ?) ON CONFLICT(operator_id) DO UPDATE SET open_ear = excluded.open_ear, "
            "closed_ear = excluded.closed_ear, mar_closed = excluded.mar_closed, pitch0 = excluded.pitch0, "
            "yaw0 = excluded.yaw0, samples = excluded.samples",
            (
                baseline.operator_id,
                baseline.open_ear,
                baseline.closed_ear,
                baseline.mar_closed,
                baseline.pitch0,
                baseline.yaw0,
                baseline.samples,
            ),
        )
