"""Importance decay and access reinforcement policies."""

from __future__ import annotations

from datetime import datetime
import math

from ladb.time import parse_iso, utc_now


def effective_importance(
    importance: float,
    updated_at: str | datetime,
    *,
    decay_lambda: float,
    now: datetime | None = None,
) -> float:
    """Return decayed importance; high-value memories are permanent."""
    if importance >= 0.8:
        return importance
    timestamp = parse_iso(updated_at) if isinstance(updated_at, str) else updated_at
    current = now or utc_now()
    age_days = max(0.0, (current - timestamp).total_seconds() / 86_400)
    return importance * math.exp(-decay_lambda * age_days)


def reinforce(importance: float, amount: float) -> float:
    return min(1.0, max(0.0, importance + amount))

