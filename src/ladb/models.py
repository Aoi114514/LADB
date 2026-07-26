"""Domain models shared by the engines and MCP adapter."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any


@dataclass(slots=True)
class Memory:
    id: int
    content: str
    summary: str | None
    category: str
    importance: float
    confidence: float
    source: str
    access_count: int
    created_at: str
    updated_at: str
    last_accessed_at: str | None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(slots=True)
class SearchResult:
    memory: Memory
    score: float
    semantic_score: float
    keyword_score: float
    effective_importance: float
    recency_score: float

    def to_dict(self) -> dict[str, Any]:
        value = self.memory.to_dict()
        value.update(
            score=round(self.score, 6),
            semantic_score=round(self.semantic_score, 6),
            keyword_score=round(self.keyword_score, 6),
            effective_importance=round(self.effective_importance, 6),
            recency_score=round(self.recency_score, 6),
        )
        return value


@dataclass(slots=True)
class WriteResult:
    saved: bool
    memory_id: int | None
    reason: str
    deduplicated: bool = False

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

