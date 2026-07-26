"""Controlled schema evolution for domain-specific structured records."""

from __future__ import annotations

import json
import re
from typing import Any

from ladb.database import Database
from ladb.time import to_iso, utc_now

_IDENTIFIER = re.compile(r"^[a-z][a-z0-9_]{0,62}$")
_SQL_TYPES = {
    "text": "TEXT",
    "integer": "INTEGER",
    "real": "REAL",
    "blob": "BLOB",
    "json": "TEXT",
    "boolean": "INTEGER",
    "datetime": "TEXT",
}


def _identifier(value: str, label: str) -> str:
    normalized = value.strip().casefold().replace("-", "_").replace(" ", "_")
    if not _IDENTIFIER.fullmatch(normalized):
        raise ValueError(
            f"{label} must start with a letter and contain only a-z, 0-9, or _"
        )
    return normalized


class SchemaEvolution:
    """Create namespaced additive tables from a constrained column schema."""

    def __init__(self, database: Database):
        self.database = database

    def extend(
        self,
        name: str,
        columns: dict[str, str],
        *,
        description: str = "",
    ) -> dict[str, Any]:
        schema_name = _identifier(name, "schema name")
        if not columns:
            raise ValueError("at least one column is required")
        if len(columns) > 64:
            raise ValueError("at most 64 columns are allowed")
        normalized: dict[str, str] = {}
        for raw_name, raw_type in columns.items():
            column_name = _identifier(raw_name, "column name")
            if column_name in {"id", "created_at", "updated_at"}:
                raise ValueError(f"{column_name} is a reserved column")
            column_type = raw_type.strip().casefold()
            if column_type not in _SQL_TYPES:
                allowed = ", ".join(sorted(_SQL_TYPES))
                raise ValueError(f"unsupported type {raw_type!r}; use one of: {allowed}")
            normalized[column_name] = column_type

        table_name = f"ladb_ext_{schema_name}"
        now = to_iso(utc_now())
        definitions = ", ".join(
            f'"{column}" {_SQL_TYPES[column_type]}'
            for column, column_type in normalized.items()
        )
        with self.database.transaction() as connection:
            existing = connection.execute(
                "SELECT columns_json FROM extension_schemas WHERE name = ?",
                (schema_name,),
            ).fetchone()
            if existing:
                existing_columns = json.loads(existing["columns_json"])
                if existing_columns != normalized:
                    raise ValueError(
                        "schema already exists with different columns; "
                        "destructive changes are not permitted"
                    )
                return {
                    "name": schema_name,
                    "table_name": table_name,
                    "columns": normalized,
                    "created": False,
                }
            connection.execute(
                f"""
                CREATE TABLE "{table_name}" (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    {definitions},
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
                """
            )
            connection.execute(
                """
                INSERT INTO extension_schemas(
                    name, table_name, columns_json, description,
                    created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    schema_name,
                    table_name,
                    json.dumps(normalized, sort_keys=True),
                    description,
                    now,
                    now,
                ),
            )
        return {
            "name": schema_name,
            "table_name": table_name,
            "columns": normalized,
            "created": True,
        }

    def insert(self, name: str, values: dict[str, Any]) -> int:
        schema_name = _identifier(name, "schema name")
        with self.database.transaction() as connection:
            row = connection.execute(
                "SELECT table_name, columns_json FROM extension_schemas WHERE name = ?",
                (schema_name,),
            ).fetchone()
            if not row:
                raise ValueError(f"unknown extension schema: {schema_name}")
            schema = json.loads(row["columns_json"])
            unknown = set(values) - set(schema)
            if unknown:
                raise ValueError(f"unknown columns: {', '.join(sorted(unknown))}")
            now = to_iso(utc_now())
            columns = list(values)
            quoted = ", ".join(f'"{column}"' for column in columns)
            placeholders = ", ".join("?" for _ in columns)
            if quoted:
                quoted += ", "
                placeholders += ", "
            parameters = [
                self._serialize(values[column], schema[column])
                for column in columns
            ]
            parameters.extend((now, now))
            cursor = connection.execute(
                f"""
                INSERT INTO "{row['table_name']}"(
                    {quoted}created_at, updated_at
                ) VALUES ({placeholders}?, ?)
                """,
                parameters,
            )
            return int(cursor.lastrowid)

    @staticmethod
    def _serialize(value: Any, column_type: str) -> Any:
        if value is None:
            return None
        if column_type == "json":
            return json.dumps(value, ensure_ascii=False, sort_keys=True)
        if column_type == "boolean":
            return int(bool(value))
        if column_type == "integer":
            return int(value)
        if column_type == "real":
            return float(value)
        if column_type == "blob" and not isinstance(value, (bytes, bytearray)):
            raise ValueError("blob values must be bytes")
        return value

    def query(
        self, name: str, *, limit: int = 100, offset: int = 0
    ) -> list[dict[str, Any]]:
        schema_name = _identifier(name, "schema name")
        if not 1 <= limit <= 500:
            raise ValueError("limit must be between 1 and 500")
        if offset < 0:
            raise ValueError("offset cannot be negative")
        with self.database.read() as connection:
            schema_row = connection.execute(
                "SELECT table_name, columns_json FROM extension_schemas WHERE name = ?",
                (schema_name,),
            ).fetchone()
            if not schema_row:
                raise ValueError(f"unknown extension schema: {schema_name}")
            schema = json.loads(schema_row["columns_json"])
            rows = connection.execute(
                f'SELECT * FROM "{schema_row["table_name"]}" '
                "ORDER BY id DESC LIMIT ? OFFSET ?",
                (limit, offset),
            ).fetchall()
        output: list[dict[str, Any]] = []
        for row in rows:
            item = dict(row)
            for column, column_type in schema.items():
                if item[column] is None:
                    continue
                if column_type == "json":
                    item[column] = json.loads(item[column])
                elif column_type == "boolean":
                    item[column] = bool(item[column])
            output.append(item)
        return output

