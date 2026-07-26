"""Entity and relationship knowledge graph backed by SQLite."""

from __future__ import annotations

from collections import deque
import json
import re
from typing import Any

from ladb.database import Database
from ladb.time import to_iso, utc_now

_TECHNICAL_ENTITY = re.compile(
    r"\b(?:[A-Z][A-Za-z0-9_.+#-]{2,}|[A-Za-z]+(?:[A-Z][A-Za-z0-9]+)+)\b"
)


class KnowledgeGraph:
    def __init__(self, database: Database):
        self.database = database

    def upsert_entity(
        self,
        name: str,
        *,
        entity_type: str = "Concept",
        description: str = "",
        metadata: dict[str, Any] | None = None,
    ) -> int:
        name = name.strip()
        entity_type = entity_type.strip() or "Concept"
        if not name:
            raise ValueError("entity name cannot be empty")
        now = to_iso(utc_now())
        metadata_json = json.dumps(
            metadata or {}, ensure_ascii=False, sort_keys=True
        )
        with self.database.transaction() as connection:
            connection.execute(
                """
                INSERT INTO entities(
                    name, type, description, metadata, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?)
                ON CONFLICT(name, type) DO UPDATE SET
                    description = CASE
                        WHEN excluded.description = '' THEN entities.description
                        ELSE excluded.description
                    END,
                    metadata = CASE
                        WHEN excluded.metadata = '{}' THEN entities.metadata
                        ELSE excluded.metadata
                    END,
                    updated_at = excluded.updated_at
                """,
                (name, entity_type, description, metadata_json, now, now),
            )
            row = connection.execute(
                "SELECT id FROM entities WHERE name = ? AND type = ?",
                (name, entity_type),
            ).fetchone()
            return int(row["id"])

    def relate(
        self,
        source: int,
        target: int,
        relation: str,
        *,
        weight: float = 1.0,
        metadata: dict[str, Any] | None = None,
    ) -> int:
        relation = relation.strip()
        if not relation:
            raise ValueError("relation cannot be empty")
        if not 0 <= weight <= 1:
            raise ValueError("weight must be between 0 and 1")
        now = to_iso(utc_now())
        metadata_json = json.dumps(
            metadata or {}, ensure_ascii=False, sort_keys=True
        )
        with self.database.transaction() as connection:
            try:
                connection.execute(
                    """
                    INSERT INTO relations(
                        source, target, relation, weight, metadata,
                        created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT(source, target, relation) DO UPDATE SET
                        weight = excluded.weight,
                        metadata = excluded.metadata,
                        updated_at = excluded.updated_at
                    """,
                    (
                        source,
                        target,
                        relation,
                        weight,
                        metadata_json,
                        now,
                        now,
                    ),
                )
            except Exception as exc:
                if "FOREIGN KEY" in str(exc):
                    raise ValueError("source and target entities must exist") from exc
                raise
            row = connection.execute(
                """
                SELECT id FROM relations
                WHERE source = ? AND target = ? AND relation = ?
                """,
                (source, target, relation),
            ).fetchone()
            return int(row["id"])

    @staticmethod
    def _entity_dict(row) -> dict[str, Any]:
        return {
            "id": int(row["id"]),
            "name": row["name"],
            "type": row["type"],
            "description": row["description"],
            "metadata": json.loads(row["metadata"]),
        }

    def query(
        self,
        name: str,
        *,
        entity_type: str | None = None,
        depth: int = 2,
        limit: int = 100,
    ) -> dict[str, Any]:
        if not name.strip():
            raise ValueError("name cannot be empty")
        if not 0 <= depth <= 5:
            raise ValueError("depth must be between 0 and 5")
        if not 1 <= limit <= 500:
            raise ValueError("limit must be between 1 and 500")
        like = f"%{name.strip()}%"
        with self.database.read() as connection:
            if entity_type:
                roots = connection.execute(
                    """
                    SELECT * FROM entities
                    WHERE name LIKE ? COLLATE NOCASE AND type = ?
                    ORDER BY CASE WHEN name = ? COLLATE NOCASE THEN 0 ELSE 1 END, name
                    LIMIT ?
                    """,
                    (like, entity_type, name.strip(), limit),
                ).fetchall()
            else:
                roots = connection.execute(
                    """
                    SELECT * FROM entities
                    WHERE name LIKE ? COLLATE NOCASE
                    ORDER BY CASE WHEN name = ? COLLATE NOCASE THEN 0 ELSE 1 END, name
                    LIMIT ?
                    """,
                    (like, name.strip(), limit),
                ).fetchall()

            entity_rows = {int(row["id"]): row for row in roots}
            relations: dict[int, dict[str, Any]] = {}
            queue = deque((int(row["id"]), 0) for row in roots)
            visited_depth: dict[int, int] = {
                int(row["id"]): 0 for row in roots
            }
            while queue and len(entity_rows) < limit:
                entity_id, current_depth = queue.popleft()
                if current_depth >= depth:
                    continue
                edges = connection.execute(
                    """
                    SELECT r.*,
                           s.name AS source_name,
                           t.name AS target_name
                    FROM relations r
                    JOIN entities s ON s.id = r.source
                    JOIN entities t ON t.id = r.target
                    WHERE r.source = ? OR r.target = ?
                    ORDER BY r.weight DESC, r.id
                    """,
                    (entity_id, entity_id),
                ).fetchall()
                for edge in edges:
                    edge_id = int(edge["id"])
                    relations[edge_id] = {
                        "id": edge_id,
                        "source": int(edge["source"]),
                        "source_name": edge["source_name"],
                        "target": int(edge["target"]),
                        "target_name": edge["target_name"],
                        "relation": edge["relation"],
                        "weight": float(edge["weight"]),
                        "metadata": json.loads(edge["metadata"]),
                    }
                    neighbor = (
                        int(edge["target"])
                        if int(edge["source"]) == entity_id
                        else int(edge["source"])
                    )
                    next_depth = current_depth + 1
                    if neighbor not in entity_rows and len(entity_rows) < limit:
                        entity_rows[neighbor] = connection.execute(
                            "SELECT * FROM entities WHERE id = ?", (neighbor,)
                        ).fetchone()
                    if next_depth < visited_depth.get(neighbor, depth + 1):
                        visited_depth[neighbor] = next_depth
                        queue.append((neighbor, next_depth))

        return {
            "roots": [int(row["id"]) for row in roots],
            "entities": [
                self._entity_dict(row)
                for _, row in sorted(entity_rows.items())
                if row is not None
            ],
            "relations": [
                relation for _, relation in sorted(relations.items())
            ],
        }

    def index_memory(
        self,
        memory_id: int,
        content: str,
        category: str,
        *,
        entities: list[str] | None = None,
    ) -> None:
        memory_entity = self.upsert_entity(
            f"memory:{memory_id}",
            entity_type="Memory",
            description=content[:500],
            metadata={"memory_id": memory_id},
        )
        category_entity = self.upsert_entity(category, entity_type="Concept")
        self.relate(memory_entity, category_entity, "instance_of")
        extracted = list(entities or [])
        extracted.extend(_TECHNICAL_ENTITY.findall(content))
        for name in dict.fromkeys(value.strip() for value in extracted if value.strip()):
            concept = self.upsert_entity(name, entity_type="Concept")
            self.relate(memory_entity, concept, "mentions")

