"""Structured project, experiment, and design-decision records."""

from __future__ import annotations

import json
from typing import Any

from ladb.database import Database
from ladb.time import to_iso, utc_now


class ProjectKnowledge:
    def __init__(self, database: Database):
        self.database = database

    def upsert_project(
        self,
        name: str,
        *,
        engine: str = "",
        genre: str = "",
        metadata: dict[str, Any] | None = None,
    ) -> int:
        if not name.strip():
            raise ValueError("project name cannot be empty")
        now = to_iso(utc_now())
        with self.database.transaction() as connection:
            connection.execute(
                """
                INSERT INTO projects(
                    name, engine, genre, metadata, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?)
                ON CONFLICT(name) DO UPDATE SET
                    engine = excluded.engine,
                    genre = excluded.genre,
                    metadata = excluded.metadata,
                    updated_at = excluded.updated_at
                """,
                (
                    name.strip(),
                    engine,
                    genre,
                    json.dumps(metadata or {}, ensure_ascii=False, sort_keys=True),
                    now,
                    now,
                ),
            )
            return int(
                connection.execute(
                    "SELECT id FROM projects WHERE name = ?", (name.strip(),)
                ).fetchone()["id"]
            )

    def record_experiment(
        self,
        *,
        algorithm: str,
        result: str,
        project_id: int | None = None,
        parameters: dict[str, Any] | None = None,
        performance: dict[str, Any] | None = None,
        score: float | None = None,
    ) -> int:
        if not algorithm.strip() or not result.strip():
            raise ValueError("algorithm and result are required")
        if score is not None and not 0 <= score <= 1:
            raise ValueError("score must be between 0 and 1")
        with self.database.transaction() as connection:
            cursor = connection.execute(
                """
                INSERT INTO algorithm_experiments(
                    project_id, algorithm, parameters, performance,
                    result, score, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    project_id,
                    algorithm,
                    json.dumps(parameters or {}, ensure_ascii=False, sort_keys=True),
                    json.dumps(performance or {}, ensure_ascii=False, sort_keys=True),
                    result,
                    score,
                    to_iso(utc_now()),
                ),
            )
            return int(cursor.lastrowid)

    def record_decision(
        self,
        *,
        decision: str,
        reason: str,
        project_id: int | None = None,
        alternatives: list[str] | None = None,
        status: str = "accepted",
    ) -> int:
        if not decision.strip() or not reason.strip():
            raise ValueError("decision and reason are required")
        now = to_iso(utc_now())
        with self.database.transaction() as connection:
            cursor = connection.execute(
                """
                INSERT INTO design_decisions(
                    project_id, decision, reason, alternatives, status,
                    created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    project_id,
                    decision,
                    reason,
                    json.dumps(alternatives or [], ensure_ascii=False),
                    status,
                    now,
                    now,
                ),
            )
            return int(cursor.lastrowid)

