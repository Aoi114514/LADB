"""Append-only behavioral events, experiences, and session state."""

from __future__ import annotations

import json
from typing import Any
import uuid

from ladb.database import Database
from ladb.time import to_iso, utc_now


class EventRecorder:
    def __init__(self, database: Database):
        self.database = database

    def record(
        self,
        *,
        action: str,
        reason: str = "",
        result: str = "",
        event_type: str = "action",
        session_id: str | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> int:
        action = action.strip()
        if not action:
            raise ValueError("action cannot be empty")
        now = to_iso(utc_now())
        with self.database.transaction() as connection:
            cursor = connection.execute(
                """
                INSERT INTO events(
                    session_id, event_type, action, reason, result,
                    metadata, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    session_id,
                    event_type.strip() or "action",
                    action,
                    reason,
                    result,
                    json.dumps(metadata or {}, ensure_ascii=False, sort_keys=True),
                    now,
                ),
            )
            return int(cursor.lastrowid)

    def record_experience(
        self,
        *,
        task: str,
        action: str,
        reason: str,
        result: str,
        score: float,
    ) -> int:
        if not all(value.strip() for value in (task, action, reason, result)):
            raise ValueError("task, action, reason, and result are required")
        if not 0 <= score <= 1:
            raise ValueError("score must be between 0 and 1")
        with self.database.transaction() as connection:
            cursor = connection.execute(
                """
                INSERT INTO experiences(
                    task, action, reason, result, score, created_at
                ) VALUES (?, ?, ?, ?, ?, ?)
                """,
                (task, action, reason, result, score, to_iso(utc_now())),
            )
            return int(cursor.lastrowid)

    def start_session(
        self, session_id: str | None = None, metadata: dict[str, Any] | None = None
    ) -> str:
        identifier = session_id.strip() if session_id else str(uuid.uuid4())
        if not identifier:
            raise ValueError("session_id cannot be empty")
        now = to_iso(utc_now())
        with self.database.transaction() as connection:
            connection.execute(
                """
                INSERT INTO sessions(id, status, metadata, created_at, updated_at)
                VALUES (?, 'active', ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    status = 'active',
                    metadata = excluded.metadata,
                    updated_at = excluded.updated_at
                """,
                (
                    identifier,
                    json.dumps(metadata or {}, ensure_ascii=False, sort_keys=True),
                    now,
                    now,
                ),
            )
        return identifier

    def set_session_state(self, session_id: str, key: str, value: Any) -> None:
        key = key.strip()
        if not key:
            raise ValueError("state key cannot be empty")
        now = to_iso(utc_now())
        encoded = json.dumps(value, ensure_ascii=False, sort_keys=True)
        with self.database.transaction() as connection:
            session = connection.execute(
                "SELECT 1 FROM sessions WHERE id = ?", (session_id,)
            ).fetchone()
            if not session:
                raise ValueError(f"unknown session: {session_id}")
            connection.execute(
                """
                INSERT INTO session_state(session_id, key, value, updated_at)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(session_id, key) DO UPDATE SET
                    value = excluded.value,
                    updated_at = excluded.updated_at
                """,
                (session_id, key, encoded, now),
            )
            connection.execute(
                "UPDATE sessions SET updated_at = ? WHERE id = ?",
                (now, session_id),
            )

    def get_session(self, session_id: str) -> dict[str, Any] | None:
        with self.database.read() as connection:
            session = connection.execute(
                "SELECT * FROM sessions WHERE id = ?", (session_id,)
            ).fetchone()
            if not session:
                return None
            states = connection.execute(
                """
                SELECT key, value, updated_at FROM session_state
                WHERE session_id = ? ORDER BY key
                """,
                (session_id,),
            ).fetchall()
        return {
            "id": session["id"],
            "status": session["status"],
            "metadata": json.loads(session["metadata"]),
            "created_at": session["created_at"],
            "updated_at": session["updated_at"],
            "state": {
                row["key"]: {
                    "value": json.loads(row["value"]),
                    "updated_at": row["updated_at"],
                }
                for row in states
            },
        }

    def end_session(self, session_id: str) -> bool:
        with self.database.transaction() as connection:
            cursor = connection.execute(
                """
                UPDATE sessions SET status = 'completed', updated_at = ?
                WHERE id = ?
                """,
                (to_iso(utc_now()), session_id),
            )
            return cursor.rowcount > 0

