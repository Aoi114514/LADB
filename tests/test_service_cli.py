from __future__ import annotations

import json

import pytest

from ladb.cli import main
from ladb.config import Settings


def test_settings_validation(tmp_path):
    with pytest.raises(ValueError):
        Settings(database_path=tmp_path / "x", embedding_dimension=4).validate()
    with pytest.raises(ValueError):
        Settings(database_path=tmp_path / "x", reinforcement=2).validate()


def test_health_and_cli(capsys, monkeypatch, tmp_path):
    monkeypatch.setenv("LADB_DATABASE_PATH", str(tmp_path / "cli.sqlite3"))
    assert main(["--health"]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["ok"] is True
    assert payload["schema_version"] == 2
    assert main(["--rebuild-index"]) == 0
    assert json.loads(capsys.readouterr().out) == {"indexed": 0}


def test_extract_memories_pipeline(service):
    output = service.extract_memories(
        "The project must remain fully offline.\nNice weather today."
    )
    assert len(output) == 1
    assert output[0]["write"]["saved"] is True
    assert service.memory_search("offline")[0]["category"] == "project"

