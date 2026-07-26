"""Configuration loaded from explicit values or environment variables."""

from __future__ import annotations

from dataclasses import dataclass
import os
from pathlib import Path


def _default_database_path() -> Path:
    data_home = os.environ.get("XDG_DATA_HOME")
    base = Path(data_home) if data_home else Path.home() / ".local" / "share"
    return base / "ladb" / "ladb.sqlite3"


@dataclass(frozen=True, slots=True)
class Settings:
    """Runtime settings for LADB."""

    database_path: Path
    embedding_provider: str = "hash"
    embedding_dimension: int = 256
    search_candidate_limit: int = 500
    decay_lambda: float = 0.015
    reinforcement: float = 0.02

    @classmethod
    def from_env(cls) -> "Settings":
        return cls(
            database_path=Path(
                os.environ.get("LADB_DATABASE_PATH", str(_default_database_path()))
            ).expanduser(),
            embedding_provider=os.environ.get("LADB_EMBEDDING_PROVIDER", "hash"),
            embedding_dimension=int(
                os.environ.get("LADB_EMBEDDING_DIMENSION", "256")
            ),
            search_candidate_limit=int(
                os.environ.get("LADB_SEARCH_CANDIDATE_LIMIT", "500")
            ),
            decay_lambda=float(os.environ.get("LADB_DECAY_LAMBDA", "0.015")),
            reinforcement=float(os.environ.get("LADB_REINFORCEMENT", "0.02")),
        )

    def validate(self) -> None:
        if self.embedding_dimension < 32:
            raise ValueError("embedding_dimension must be at least 32")
        if self.search_candidate_limit < 1:
            raise ValueError("search_candidate_limit must be positive")
        if self.decay_lambda < 0:
            raise ValueError("decay_lambda cannot be negative")
        if not 0 <= self.reinforcement <= 1:
            raise ValueError("reinforcement must be between 0 and 1")

