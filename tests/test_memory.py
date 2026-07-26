from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest

from ladb.memory.decay import effective_importance, reinforce
from ladb.memory.extractor import MemoryExtractor


def test_low_importance_is_ignored(service):
    result = service.memory_write("Temporary build progress", importance=0.49)
    assert result == {
        "saved": False,
        "memory_id": None,
        "reason": "importance_below_threshold",
        "deduplicated": False,
    }


def test_memory_write_deduplicates_and_updates(service):
    first = service.memory_write(
        "DAG generation reduces retry cost",
        category="algorithm",
        importance=0.7,
    )
    second = service.memory_write(
        "  DAG   generation reduces retry cost ",
        category="design",
        importance=0.9,
    )
    assert first["memory_id"] == second["memory_id"]
    assert second["deduplicated"] is True
    memory = service.memory.get(first["memory_id"])
    assert memory is not None
    assert memory.importance == 0.9
    assert memory.category == "design"


def test_hybrid_search_ranks_keyword_match_and_reinforces(service):
    first = service.memory_write(
        "DAG generation reduces retry cost",
        category="algorithm",
        importance=0.8,
    )
    service.memory_write(
        "UI panels use a blue background",
        category="design",
        importance=0.8,
    )
    results = service.memory_search("DAG retry", limit=2)
    assert results[0]["id"] == first["memory_id"]
    assert results[0]["keyword_score"] > 0
    assert results[0]["semantic_score"] > 0
    assert results[0]["access_count"] == 1
    assert results[0]["importance"] == pytest.approx(0.82)


def test_search_filters_category_and_validates_limits(service):
    service.memory_write("Godot uses nodes", category="engine", importance=0.8)
    service.memory_write("Godot game rule", category="design", importance=0.8)
    results = service.memory_search("Godot", category="engine")
    assert len(results) == 1
    assert results[0]["category"] == "engine"
    with pytest.raises(ValueError, match="limit"):
        service.memory_search("Godot", limit=0)
    with pytest.raises(ValueError, match="query"):
        service.memory_search(" ")


def test_rebuild_fts_index(service):
    service.memory_write("Entity component system", importance=0.8)
    with service.database.transaction() as connection:
        connection.execute("DELETE FROM memories_fts")
    assert service.memory.rebuild_index() == 1
    assert service.memory_search("component")[0]["content"] == "Entity component system"


def test_decay_and_permanent_memory_policy():
    now = datetime(2026, 1, 31, tzinfo=UTC)
    old = now - timedelta(days=30)
    decayed = effective_importance(
        0.7, old, decay_lambda=0.1, now=now
    )
    assert decayed < 0.1
    assert effective_importance(
        0.8, old, decay_lambda=100, now=now
    ) == 0.8
    assert reinforce(0.99, 0.2) == 1.0


def test_extractor_is_conservative():
    extractor = MemoryExtractor()
    candidates = extractor.extract(
        "你好。\nWe decided to use a DAG because retries exploded.\nThanks!"
    )
    assert len(candidates) == 1
    assert candidates[0].category == "decision"
    assert candidates[0].importance >= 0.8

