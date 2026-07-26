from __future__ import annotations

import pytest


def test_entity_relation_and_bounded_query(service):
    godot = service.graph.upsert_entity(
        "Godot4.7", entity_type="Engine", metadata={"language": "C#"}
    )
    procgen = service.graph.upsert_entity("Procedural Generation")
    relation = service.graph.relate(godot, procgen, "suitable_for", weight=0.9)
    result = service.graph.query("Godot", depth=1)
    assert result["roots"] == [godot]
    assert {entity["name"] for entity in result["entities"]} == {
        "Godot4.7",
        "Procedural Generation",
    }
    assert result["relations"][0]["id"] == relation
    assert result["relations"][0]["relation"] == "suitable_for"


def test_graph_upserts_without_duplicates(service):
    first = service.graph.upsert_entity("DAG", description="old")
    second = service.graph.upsert_entity("dag", description="new")
    assert first == second
    assert service.graph.query("DAG")["entities"][0]["description"] == "new"


def test_memory_write_updates_graph(service):
    written = service.memory_write(
        "Godot procedural generation must maintain DAG",
        category="rule",
        importance=0.9,
        entities=["Procedural Generation"],
    )
    graph = service.graph.query("Procedural Generation", depth=1)
    assert f"memory:{written['memory_id']}" in {
        entity["name"] for entity in graph["entities"]
    }


def test_relation_requires_existing_entities(service):
    with pytest.raises(ValueError, match="must exist"):
        service.graph.relate(999, 1000, "invalid")

