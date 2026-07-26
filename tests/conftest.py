from __future__ import annotations

from pathlib import Path
import sys

import pytest

sys.path.insert(0, str(Path(__file__).parents[1] / "src"))

from ladb import LADBService, Settings


@pytest.fixture
def settings(tmp_path: Path) -> Settings:
    return Settings(
        database_path=tmp_path / "ladb.sqlite3",
        embedding_dimension=64,
        search_candidate_limit=100,
    )


@pytest.fixture
def service(settings: Settings) -> LADBService:
    return LADBService(settings)

