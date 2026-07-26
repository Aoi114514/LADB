from __future__ import annotations

import pytest


def test_events_experiences_and_sessions(service):
    session_id = service.events.start_session("session-1", {"task": "generation"})
    service.events.set_session_state(session_id, "seed", 42)
    event_id = service.events.record(
        action="generated graph",
        reason="test connectivity",
        result="connected",
        session_id=session_id,
    )
    experience_id = service.events.record_experience(
        task="generate map",
        action="use DAG",
        reason="prevent cycles",
        result="success",
        score=0.9,
    )
    assert event_id == 1
    assert experience_id == 1
    session = service.events.get_session(session_id)
    assert session["state"]["seed"]["value"] == 42
    assert service.events.end_session(session_id) is True
    assert service.events.get_session(session_id)["status"] == "completed"


def test_session_state_requires_session(service):
    with pytest.raises(ValueError, match="unknown session"):
        service.events.set_session_state("missing", "x", 1)


def test_reflection_creates_experience_and_memory(service):
    result = service.reflection.reflect(
        task="Generate a dungeon",
        worked="Maintaining a DAG",
        failed="Uniform random edges caused retries",
        remember="Validate connectivity before decorating rooms",
        avoid="Unbounded generation retries",
        score=0.8,
    )
    assert result["experience_id"] == 1
    assert len(result["memory_ids"]) == 2
    search = service.memory_search("connectivity decorating")
    assert search[0]["category"] == "reflection"


def test_game_development_records(service):
    project_id = service.projects.upsert_project(
        "Arrow Generator", engine="Godot 4.7", genre="tool"
    )
    experiment_id = service.projects.record_experiment(
        project_id=project_id,
        algorithm="DAG generator",
        parameters={"nodes": 100},
        performance={"ms": 4.2},
        result="passed",
        score=0.95,
    )
    decision_id = service.projects.record_decision(
        project_id=project_id,
        decision="Use a DAG",
        reason="Bound retry cost",
        alternatives=["random graph"],
    )
    assert (project_id, experiment_id, decision_id) == (1, 1, 1)

