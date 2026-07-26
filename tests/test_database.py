from __future__ import annotations

import sqlite3

from ladb.database import Database
from ladb.database.migration import discover_migrations


def test_migrations_are_discoverable_and_idempotent(tmp_path):
    database = Database(tmp_path / "memory.sqlite3")
    assert [item.version for item in discover_migrations()] == [1, 2]
    assert database.initialize() == [1, 2]
    assert database.initialize() == []
    assert database.health()["schema_version"] == 2


def test_database_enables_foreign_keys_and_wal(tmp_path):
    database = Database(tmp_path / "memory.sqlite3")
    database.initialize()
    with database.read() as connection:
        assert connection.execute("PRAGMA foreign_keys").fetchone()[0] == 1
        assert connection.execute("PRAGMA journal_mode").fetchone()[0] == "wal"


def test_transaction_rolls_back_on_error(tmp_path):
    database = Database(tmp_path / "memory.sqlite3")
    database.initialize()
    try:
        with database.transaction() as connection:
            connection.execute(
                """
                INSERT INTO experiences(task, action, reason, result, score, created_at)
                VALUES ('t', 'a', 'r', 'x', 0.5, 'now')
                """
            )
            raise RuntimeError("stop")
    except RuntimeError:
        pass
    with database.read() as connection:
        count = connection.execute("SELECT COUNT(*) FROM experiences").fetchone()[0]
    assert count == 0


def test_sql_constraints_reject_invalid_importance(tmp_path):
    database = Database(tmp_path / "memory.sqlite3")
    database.initialize()
    with database.transaction() as connection:
        try:
            connection.execute(
                """
                INSERT INTO memories(
                    content, category, importance, confidence, source,
                    fingerprint, created_at, updated_at
                ) VALUES ('x', 'general', 2, .5, 'test', 'f', 'now', 'now')
                """
            )
        except sqlite3.IntegrityError:
            pass
        else:
            raise AssertionError("invalid importance was accepted")

