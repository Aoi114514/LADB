"""Hybrid retrieval scoring."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
import math

from ladb.time import parse_iso, utc_now


@dataclass(frozen=True, slots=True)
class RankingWeights:
    semantic: float = 0.40
    keyword: float = 0.25
    importance: float = 0.20
    recency: float = 0.10
    access: float = 0.05

    def __post_init__(self) -> None:
        total = (
            self.semantic
            + self.keyword
            + self.importance
            + self.recency
            + self.access
        )
        if not math.isclose(total, 1.0, abs_tol=1e-9):
            raise ValueError("ranking weights must total 1.0")


def recency_score(
    updated_at: str | datetime, *, now: datetime | None = None
) -> float:
    timestamp = parse_iso(updated_at) if isinstance(updated_at, str) else updated_at
    age_days = max(0.0, ((now or utc_now()) - timestamp).total_seconds() / 86_400)
    return math.exp(-age_days / 30.0)


def access_score(access_count: int) -> float:
    return min(1.0, math.log1p(max(0, access_count)) / math.log(101))


def hybrid_score(
    *,
    semantic: float,
    keyword: float,
    importance: float,
    recency: float,
    access_count: int,
    weights: RankingWeights,
) -> float:
    semantic_normalized = (max(-1.0, min(1.0, semantic)) + 1.0) / 2.0
    return (
        weights.semantic * semantic_normalized
        + weights.keyword * max(0.0, min(1.0, keyword))
        + weights.importance * max(0.0, min(1.0, importance))
        + weights.recency * max(0.0, min(1.0, recency))
        + weights.access * access_score(access_count)
    )

