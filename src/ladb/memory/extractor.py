"""Conservative offline extraction of durable memory candidates."""

from __future__ import annotations

from dataclasses import dataclass
import re

_SENTENCE_BREAK = re.compile(r"(?<=[。！？.!?])\s+|\n+")
_IGNORE = re.compile(
    r"^(hi|hello|thanks|thank you|好的|你好|谢谢|收到|ok|okay)[!！。. ]*$",
    re.IGNORECASE,
)

_SIGNALS: tuple[tuple[re.Pattern[str], float, str], ...] = (
    (
        re.compile(r"\b(decid(?:e|ed)|choose|architecture|design)\b|决定|架构|设计选择", re.I),
        0.82,
        "decision",
    ),
    (
        re.compile(r"\b(fail(?:ed|ure)?|bug|error|avoid)\b|失败|错误|避免", re.I),
        0.78,
        "experience",
    ),
    (
        re.compile(r"\b(prefer|always|never)\b|偏好|总是|永不", re.I),
        0.75,
        "preference",
    ),
    (
        re.compile(r"\b(project|requirement|constraint|must)\b|项目|需求|约束|必须", re.I),
        0.72,
        "project",
    ),
)


@dataclass(frozen=True, slots=True)
class MemoryCandidate:
    content: str
    category: str
    importance: float
    confidence: float


class MemoryExtractor:
    """Extract only sentences carrying durable decision or experience signals."""

    def extract(self, text: str) -> list[MemoryCandidate]:
        candidates: list[MemoryCandidate] = []
        for raw_sentence in _SENTENCE_BREAK.split(text.strip()):
            sentence = raw_sentence.strip()
            if len(sentence) < 8 or _IGNORE.match(sentence):
                continue
            best: tuple[float, str] | None = None
            for pattern, importance, category in _SIGNALS:
                if pattern.search(sentence) and (
                    best is None or importance > best[0]
                ):
                    best = (importance, category)
            if best is None:
                continue
            candidates.append(
                MemoryCandidate(
                    content=sentence,
                    category=best[1],
                    importance=best[0],
                    confidence=0.75,
                )
            )
        return candidates

