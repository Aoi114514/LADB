"""Transactional, checksum-aware SQL migration runner."""

from __future__ import annotations

from dataclasses import dataclass
import hashlib
from importlib import resources
import re
import sqlite3

from ladb.time import to_iso, utc_now

_MIGRATION_NAME = re.compile(r"^(?P<version>\d{3})_[a-z0-9_]+\.sql$")


@dataclass(frozen=True, slots=True)
class Migration:
    version: int
    name: str
    sql: str
    checksum: str


def discover_migrations() -> list[Migration]:
    directory = resources.files("ladb.database").joinpath("migrations")
    migrations: list[Migration] = []
    for item in directory.iterdir():
        match = _MIGRATION_NAME.match(item.name)
        if not match:
            continue
        sql = item.read_text(encoding="utf-8")
        migrations.append(
            Migration(
                version=int(match.group("version")),
                name=item.name,
                sql=sql,
                checksum=hashlib.sha256(sql.encode("utf-8")).hexdigest(),
            )
        )
    migrations.sort(key=lambda migration: migration.version)
    return migrations


class MigrationError(RuntimeError):
    """Raised when an applied migration differs from the packaged migration."""


def migrate(connection: sqlite3.Connection) -> list[int]:
    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS schema_migrations (
            version INTEGER PRIMARY KEY,
            name TEXT NOT NULL,
            checksum TEXT NOT NULL,
            applied_at TEXT NOT NULL
        )
        """
    )
    applied = {
        row["version"]: row
        for row in connection.execute(
            "SELECT version, name, checksum FROM schema_migrations"
        )
    }
    newly_applied: list[int] = []
    for migration in discover_migrations():
        existing = applied.get(migration.version)
        if existing:
            if (
                existing["name"] != migration.name
                or existing["checksum"] != migration.checksum
            ):
                raise MigrationError(
                    f"migration {migration.version} does not match its applied checksum"
                )
            continue

        # executescript controls the transaction itself. Values interpolated below are
        # generated from trusted package resources, not user input.
        escaped_name = migration.name.replace("'", "''")
        escaped_checksum = migration.checksum.replace("'", "''")
        applied_at = to_iso(utc_now()).replace("'", "''")
        script = (
            "BEGIN IMMEDIATE;\n"
            f"{migration.sql}\n"
            "INSERT INTO schema_migrations(version, name, checksum, applied_at) "
            f"VALUES ({migration.version}, '{escaped_name}', "
            f"'{escaped_checksum}', '{applied_at}');\n"
            "COMMIT;"
        )
        try:
            connection.executescript(script)
        except sqlite3.Error:
            if connection.in_transaction:
                connection.rollback()
            raise
        newly_applied.append(migration.version)
    return newly_applied

