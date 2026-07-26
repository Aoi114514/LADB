"""Composition root for all LADB engines."""

from __future__ import annotations

from typing import Any

from ladb.config import Settings
from ladb.database import Database
from ladb.event import EventRecorder
from ladb.graph import KnowledgeGraph, SchemaEvolution
from ladb.memory.extractor import MemoryExtractor
from ladb.memory.manager import MemoryManager
from ladb.memory.reflection import ReflectionEngine
from ladb.project import ProjectKnowledge
from ladb.vector.embedding import EmbeddingProvider, create_embedding


class LADBService:
    """High-level API shared by Python callers and MCP tools."""

    def __init__(
        self,
        settings: Settings,
        *,
        embedding: EmbeddingProvider | None = None,
    ):
        settings.validate()
        self.settings = settings
        self.database = Database(settings.database_path)
        self.applied_migrations = self.database.initialize()
        self.embedding = embedding or create_embedding(
            settings.embedding_provider,
            dimension=settings.embedding_dimension,
        )
        self.memory = MemoryManager(
            self.database,
            self.embedding,
            decay_lambda=settings.decay_lambda,
            reinforcement=settings.reinforcement,
            candidate_limit=settings.search_candidate_limit,
        )
        self.graph = KnowledgeGraph(self.database)
        self.events = EventRecorder(self.database)
        self.schemas = SchemaEvolution(self.database)
        self.extractor = MemoryExtractor()
        self.reflection = ReflectionEngine(self.memory, self.events)
        self.projects = ProjectKnowledge(self.database)

    def memory_write(
        self,
        content: str,
        *,
        summary: str | None = None,
        category: str = "general",
        importance: float = 0.7,
        confidence: float = 0.8,
        source: str = "agent",
        entities: list[str] | None = None,
    ) -> dict[str, Any]:
        result = self.memory.write(
            content,
            summary=summary,
            category=category,
            importance=importance,
            confidence=confidence,
            source=source,
        )
        if result.memory_id is not None:
            self.graph.index_memory(
                result.memory_id,
                content,
                category,
                entities=entities,
            )
        return result.to_dict()

    def memory_search(
        self,
        query: str,
        *,
        limit: int = 10,
        category: str | None = None,
        minimum_score: float = 0.0,
    ) -> list[dict[str, Any]]:
        return [
            item.to_dict()
            for item in self.memory.search(
                query,
                limit=limit,
                category=category,
                minimum_score=minimum_score,
            )
        ]

    def extract_memories(
        self, text: str, *, source: str = "extractor"
    ) -> list[dict[str, Any]]:
        output: list[dict[str, Any]] = []
        for candidate in self.extractor.extract(text):
            result = self.memory_write(
                candidate.content,
                category=candidate.category,
                importance=candidate.importance,
                confidence=candidate.confidence,
                source=source,
            )
            output.append(
                {
                    "candidate": {
                        "content": candidate.content,
                        "category": candidate.category,
                        "importance": candidate.importance,
                        "confidence": candidate.confidence,
                    },
                    "write": result,
                }
            )
        return output

    def health(self) -> dict[str, Any]:
        result = self.database.health()
        result.update(
            version="1.0.0",
            embedding_model=self.embedding.model_name,
            embedding_dimension=self.embedding.dimension,
        )
        return result

