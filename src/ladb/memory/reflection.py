"""Task reflection that turns outcomes into experience and durable memory."""

from __future__ import annotations

from typing import Any

from ladb.event import EventRecorder
from ladb.memory.manager import MemoryManager


class ReflectionEngine:
    def __init__(self, memory: MemoryManager, events: EventRecorder):
        self.memory = memory
        self.events = events

    def reflect(
        self,
        *,
        task: str,
        worked: str,
        failed: str,
        remember: str,
        avoid: str,
        score: float,
    ) -> dict[str, Any]:
        if not task.strip():
            raise ValueError("task cannot be empty")
        action = worked.strip() or "No successful action recorded"
        reason = (
            f"Worked: {worked.strip() or 'n/a'}; "
            f"Failed: {failed.strip() or 'n/a'}"
        )
        result = (
            f"Remember: {remember.strip() or 'n/a'}; "
            f"Avoid: {avoid.strip() or 'n/a'}"
        )
        experience_id = self.events.record_experience(
            task=task,
            action=action,
            reason=reason,
            result=result,
            score=score,
        )
        memory_ids: list[int] = []
        if remember.strip():
            saved = self.memory.write(
                remember,
                category="reflection",
                importance=max(0.7, score),
                confidence=0.85,
                source=f"reflection:{experience_id}",
            )
            if saved.memory_id is not None:
                memory_ids.append(saved.memory_id)
        if avoid.strip():
            saved = self.memory.write(
                f"Avoid: {avoid.strip()}",
                category="failure",
                importance=max(0.75, 1.0 - score / 2.0),
                confidence=0.85,
                source=f"reflection:{experience_id}",
            )
            if saved.memory_id is not None:
                memory_ids.append(saved.memory_id)
        return {
            "experience_id": experience_id,
            "memory_ids": memory_ids,
        }

