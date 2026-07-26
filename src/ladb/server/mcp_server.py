"""FastMCP server exposing the local cognitive database."""

from __future__ import annotations

import json
from typing import Any

from ladb.bundled_skills import list_bundled_skills, read_bundled_skill_file
from ladb.config import Settings
from ladb.service import LADBService

try:
    from fastmcp import FastMCP
except ImportError:  # pragma: no cover - produces a useful CLI error without dependency
    FastMCP = None  # type: ignore[assignment,misc]


def create_mcp_server(
    *,
    settings: Settings | None = None,
    service: LADBService | None = None,
) -> Any:
    """Build a FastMCP server; initialize storage lazily unless a service is supplied."""
    if FastMCP is None:
        raise RuntimeError(
            "FastMCP is not installed; install the project with `pip install -e .`"
        )
    if settings is not None and service is not None:
        raise ValueError("pass settings or service, not both")

    cached_service = service

    def get_service() -> LADBService:
        nonlocal cached_service
        if cached_service is None:
            cached_service = LADBService(settings or Settings.from_env())
        return cached_service

    mcp = FastMCP(
        "LADB",
        instructions=(
            "Local-first cognitive storage for durable memories, behavioral "
            "experience, knowledge graphs, session state, and controlled domain "
            "schemas. Search existing memory before writing duplicates. "
            "Read ladb://skills to discover the agent guidance bundled with LADB."
        ),
    )

    @mcp.resource(
        "ladb://skills",
        mime_type="application/json",
        annotations={"readOnlyHint": True, "idempotentHint": True},
    )
    def bundled_skill_index() -> str:
        """List the agent skills distributed with this LADB installation."""
        return json.dumps(
            {"schema_version": 1, "skills": list_bundled_skills()},
            ensure_ascii=False,
        )

    @mcp.resource(
        "ladb://skills/{skill_name}/{file_path*}",
        mime_type="text/plain",
        annotations={"readOnlyHint": True, "idempotentHint": True},
    )
    def bundled_skill_file(skill_name: str, file_path: str) -> str:
        """Read one file from an agent skill distributed with LADB."""
        return read_bundled_skill_file(skill_name, file_path)

    @mcp.tool
    def memory_write(
        content: str,
        category: str = "general",
        importance: float = 0.7,
        confidence: float = 0.8,
        summary: str | None = None,
        source: str = "agent",
        entities: list[str] | None = None,
    ) -> dict[str, Any]:
        """Save durable knowledge; values below importance 0.5 are ignored."""
        return get_service().memory_write(
            content,
            summary=summary,
            category=category,
            importance=importance,
            confidence=confidence,
            source=source,
            entities=entities,
        )

    @mcp.tool
    def memory_search(
        query: str,
        limit: int = 10,
        category: str | None = None,
        minimum_score: float = 0.0,
    ) -> list[dict[str, Any]]:
        """Search using embeddings, FTS5, importance, recency, and access history."""
        return get_service().memory_search(
            query,
            limit=limit,
            category=category,
            minimum_score=minimum_score,
        )

    @mcp.tool
    def knowledge_query(
        name: str,
        entity_type: str | None = None,
        depth: int = 2,
        limit: int = 100,
    ) -> dict[str, Any]:
        """Query matching entities and traverse incoming/outgoing relationships."""
        return get_service().graph.query(
            name, entity_type=entity_type, depth=depth, limit=limit
        )

    @mcp.tool
    def entity_write(
        name: str,
        entity_type: str = "Concept",
        description: str = "",
        metadata: dict[str, Any] | None = None,
    ) -> dict[str, int]:
        """Create or update a knowledge-graph entity."""
        identifier = get_service().graph.upsert_entity(
            name,
            entity_type=entity_type,
            description=description,
            metadata=metadata,
        )
        return {"entity_id": identifier}

    @mcp.tool
    def relation_write(
        source_id: int,
        target_id: int,
        relation: str,
        weight: float = 1.0,
        metadata: dict[str, Any] | None = None,
    ) -> dict[str, int]:
        """Create or update a directed relationship between two entities."""
        identifier = get_service().graph.relate(
            source_id,
            target_id,
            relation,
            weight=weight,
            metadata=metadata,
        )
        return {"relation_id": identifier}

    @mcp.tool
    def event_record(
        action: str,
        reason: str = "",
        result: str = "",
        event_type: str = "action",
        session_id: str | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> dict[str, int]:
        """Record an agent behavior together with its reason and result."""
        identifier = get_service().events.record(
            action=action,
            reason=reason,
            result=result,
            event_type=event_type,
            session_id=session_id,
            metadata=metadata,
        )
        return {"event_id": identifier}

    @mcp.tool
    def experience_record(
        task: str,
        action: str,
        reason: str,
        result: str,
        score: float,
    ) -> dict[str, int]:
        """Record why an action was chosen and how well it worked."""
        identifier = get_service().events.record_experience(
            task=task,
            action=action,
            reason=reason,
            result=result,
            score=score,
        )
        return {"experience_id": identifier}

    @mcp.tool
    def memory_extract(
        text: str, source: str = "extractor"
    ) -> list[dict[str, Any]]:
        """Conservatively extract durable decisions, preferences, and failures."""
        return get_service().extract_memories(text, source=source)

    @mcp.tool
    def reflection_record(
        task: str,
        worked: str,
        failed: str,
        remember: str,
        avoid: str,
        score: float,
    ) -> dict[str, Any]:
        """Turn a completed task reflection into experience and durable memories."""
        return get_service().reflection.reflect(
            task=task,
            worked=worked,
            failed=failed,
            remember=remember,
            avoid=avoid,
            score=score,
        )

    @mcp.tool
    def schema_extend(
        name: str,
        columns: dict[str, str],
        description: str = "",
    ) -> dict[str, Any]:
        """Create an additive, namespaced domain table using safe column types."""
        return get_service().schemas.extend(
            name, columns, description=description
        )

    @mcp.tool
    def schema_record(name: str, values: dict[str, Any]) -> dict[str, int]:
        """Insert a record into an agent-created domain schema."""
        return {"record_id": get_service().schemas.insert(name, values)}

    @mcp.tool
    def schema_query(
        name: str, limit: int = 100, offset: int = 0
    ) -> list[dict[str, Any]]:
        """Read records from an agent-created domain schema."""
        return get_service().schemas.query(name, limit=limit, offset=offset)

    @mcp.tool
    def session_start(
        session_id: str | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> dict[str, str]:
        """Start or resume a local agent session."""
        return {
            "session_id": get_service().events.start_session(
                session_id, metadata
            )
        }

    @mcp.tool
    def session_state_set(
        session_id: str, key: str, value: Any
    ) -> dict[str, bool]:
        """Persist one JSON-compatible session state value."""
        get_service().events.set_session_state(session_id, key, value)
        return {"saved": True}

    @mcp.tool
    def session_get(session_id: str) -> dict[str, Any] | None:
        """Return session metadata and all persisted state."""
        return get_service().events.get_session(session_id)

    @mcp.tool
    def session_end(session_id: str) -> dict[str, bool]:
        """Mark a session completed while retaining its state."""
        return {"ended": get_service().events.end_session(session_id)}

    @mcp.tool
    def project_write(
        name: str,
        engine: str = "",
        genre: str = "",
        metadata: dict[str, Any] | None = None,
    ) -> dict[str, int]:
        """Create or update game-project knowledge."""
        return {
            "project_id": get_service().projects.upsert_project(
                name, engine=engine, genre=genre, metadata=metadata
            )
        }

    @mcp.tool
    def algorithm_experiment_record(
        algorithm: str,
        result: str,
        project_id: int | None = None,
        parameters: dict[str, Any] | None = None,
        performance: dict[str, Any] | None = None,
        score: float | None = None,
    ) -> dict[str, int]:
        """Record algorithm inputs, performance, result, and score."""
        return {
            "experiment_id": get_service().projects.record_experiment(
                algorithm=algorithm,
                result=result,
                project_id=project_id,
                parameters=parameters,
                performance=performance,
                score=score,
            )
        }

    @mcp.tool
    def design_decision_record(
        decision: str,
        reason: str,
        project_id: int | None = None,
        alternatives: list[str] | None = None,
        status: str = "accepted",
    ) -> dict[str, int]:
        """Record a design decision, rationale, alternatives, and status."""
        return {
            "decision_id": get_service().projects.record_decision(
                decision=decision,
                reason=reason,
                project_id=project_id,
                alternatives=alternatives,
                status=status,
            )
        }

    @mcp.tool
    def ladb_health() -> dict[str, Any]:
        """Check database integrity, migration version, and embedding provider."""
        return get_service().health()

    return mcp


# A conventional module-level server for `fastmcp run`. Storage remains lazy.
mcp = create_mcp_server() if FastMCP is not None else None
