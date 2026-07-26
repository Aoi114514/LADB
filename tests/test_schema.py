from __future__ import annotations

import pytest


def test_schema_extend_insert_and_query(service):
    created = service.schemas.extend(
        "npc_relation",
        {
            "npc_id": "integer",
            "emotion": "text",
            "relation": "text",
            "friendly": "boolean",
            "details": "json",
        },
        description="NPC relationship state",
    )
    assert created["created"] is True
    record_id = service.schemas.insert(
        "npc_relation",
        {
            "npc_id": 7,
            "emotion": "curious",
            "relation": "ally",
            "friendly": True,
            "details": {"trust": 0.8},
        },
    )
    records = service.schemas.query("npc_relation")
    assert records[0]["id"] == record_id
    assert records[0]["friendly"] is True
    assert records[0]["details"] == {"trust": 0.8}


def test_schema_extension_is_idempotent_but_not_destructive(service):
    service.schemas.extend("metrics", {"fps": "real"})
    same = service.schemas.extend("metrics", {"fps": "real"})
    assert same["created"] is False
    with pytest.raises(ValueError, match="different columns"):
        service.schemas.extend("metrics", {"frame_time": "real"})


@pytest.mark.parametrize(
    ("name", "columns"),
    [
        ("bad;drop", {"value": "text"}),
        ("safe", {"bad-name!": "text"}),
        ("safe", {"value": "sql"}),
        ("safe", {"id": "integer"}),
    ],
)
def test_schema_rejects_unsafe_definitions(service, name, columns):
    with pytest.raises(ValueError):
        service.schemas.extend(name, columns)


def test_schema_rejects_unknown_record_fields(service):
    service.schemas.extend("npc", {"name": "text"})
    with pytest.raises(ValueError, match="unknown columns"):
        service.schemas.insert("npc", {"health": 10})

