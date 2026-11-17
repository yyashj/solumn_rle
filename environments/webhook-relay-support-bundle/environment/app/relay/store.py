"""SQLite storage for received events and their per-destination deliveries.

We keep the exact outbound request (headers + body) on each delivery row so
`relay replay` can resend byte-for-byte what the destination should have got.
"""

from __future__ import annotations

import json
import sqlite3
import time
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS events (
    id          TEXT PRIMARY KEY,
    type        TEXT NOT NULL,
    received_at REAL NOT NULL,
    payload     TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS deliveries (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    event_id         TEXT NOT NULL REFERENCES events(id),
    destination      TEXT NOT NULL,
    status           TEXT NOT NULL DEFAULT 'pending',
    attempts         INTEGER NOT NULL DEFAULT 0,
    next_attempt_at  REAL NOT NULL,
    last_status_code INTEGER,
    last_error       TEXT,
    request_headers  TEXT,
    request_body     TEXT,
    updated_at       REAL NOT NULL,
    UNIQUE (event_id, destination)
);
CREATE INDEX IF NOT EXISTS deliveries_due ON deliveries(status, next_attempt_at);
"""

STATUSES = ("pending", "retrying", "delivered", "dead")


class Store:
    def __init__(self, path: Path):
        path.parent.mkdir(parents=True, exist_ok=True)
        self.path = path
        self.db = sqlite3.connect(path)
        self.db.row_factory = sqlite3.Row
        self.db.executescript(SCHEMA)

    def close(self) -> None:
        self.db.close()

    # events -----------------------------------------------------------------
    def add_event(self, event: dict, received_at: float | None = None) -> bool:
        cur = self.db.execute(
            "INSERT OR IGNORE INTO events (id, type, received_at, payload) VALUES (?, ?, ?, ?)",
            (event["id"], event["type"], received_at or time.time(), json.dumps(event, sort_keys=True)),
        )
        self.db.commit()
        return cur.rowcount == 1

    def event(self, event_id: str) -> dict | None:
        row = self.db.execute("SELECT * FROM events WHERE id = ?", (event_id,)).fetchone()
        return dict(row) if row else None

    # deliveries -------------------------------------------------------------
    def enqueue(self, event_id: str, destination: str, now: float) -> None:
        self.db.execute(
            "INSERT OR IGNORE INTO deliveries (event_id, destination, next_attempt_at, updated_at)"
            " VALUES (?, ?, ?, ?)",
            (event_id, destination, now, now),
        )
        self.db.commit()

    def due(self, now: float) -> list[sqlite3.Row]:
        return self.db.execute(
            "SELECT d.*, e.type AS event_type, e.payload FROM deliveries d JOIN events e ON e.id = d.event_id"
            " WHERE d.status IN ('pending', 'retrying') AND d.next_attempt_at <= ?"
            " ORDER BY d.next_attempt_at, d.id",
            (now,),
        ).fetchall()

    def record_attempt(self, delivery_id: int, *, status: str, code: int | None, error: str | None,
                       headers: dict, body: str, next_attempt_at: float, now: float) -> None:
        assert status in STATUSES, status
        self.db.execute(
            "UPDATE deliveries SET status = ?, attempts = attempts + 1, last_status_code = ?, last_error = ?,"
            " request_headers = ?, request_body = ?, next_attempt_at = ?, updated_at = ? WHERE id = ?",
            (status, code, error, json.dumps(headers), body, next_attempt_at, now, delivery_id),
        )
        self.db.commit()

    def delivery(self, delivery_id: int) -> dict | None:
        row = self.db.execute(
            "SELECT d.*, e.type AS event_type FROM deliveries d JOIN events e ON e.id = d.event_id WHERE d.id = ?",
            (delivery_id,),
        ).fetchone()
        return _decode(row) if row else None

    def recent(self, limit: int = 50, since: float | None = None) -> list[dict]:
        """Most recently updated deliveries first, with the stored request decoded."""
        sql = ("SELECT d.*, e.type AS event_type FROM deliveries d JOIN events e ON e.id = d.event_id"
               " WHERE d.updated_at >= ? ORDER BY d.updated_at DESC, d.id DESC LIMIT ?")
        rows = self.db.execute(sql, (since or 0, limit)).fetchall()
        return [_decode(r) for r in rows]

    def counts(self) -> dict[str, dict[str, int]]:
        by_status = {s: 0 for s in STATUSES}
        by_dest: dict[str, int] = {}
        for row in self.db.execute("SELECT destination, status, COUNT(*) n FROM deliveries GROUP BY 1, 2"):
            by_status[row["status"]] += row["n"]
            by_dest[row["destination"]] = by_dest.get(row["destination"], 0) + row["n"]
        return {"by_status": by_status, "by_destination": by_dest}


def _decode(row: sqlite3.Row) -> dict:
    data = dict(row)
    data["request_headers"] = json.loads(data["request_headers"]) if data.get("request_headers") else {}
    return data
