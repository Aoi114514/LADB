"""Long-term memory write and hybrid search orchestration."""

from __future__ import annotations

import hashlib
import re
import sqlite3

from ladb.database import Database
from ladb.memory.decay import effective_importance, reinforce
from ladb.memory.ranking import (
    RankingWeights,
    hybrid_score,
    recency_score,
)
from ladb.models import Memory, SearchResult, WriteResult
from ladb.time import to_iso, utc_now
from ladb.vector.embedding import EmbeddingProvider
from ladb.vector.search import cosine_similarity, pack_vector, unpack_vector

_SEARCH_TOKEN = re.compile(r"[A-Za-z0-9_]+|[\u3400-\u9fff]", re.UNICODE)


def _bounded(value: float, name: str) -> float:
    if not 0.0 <= value <= 1.0:
        raise ValueError(f"{name} must be between 0 and 1")
    return float(value)


class MemoryManager:
    def __init__(
        self,
        database: Database,
        embedding: EmbeddingProvider,
        *,
        decay_lambda: float = 0.015,
        reinforcement: float = 0.02,
        candidate_limit: int = 500,
        weights: RankingWeights | None = None,
    ):
        self.database = database
        self.embedding = embedding
        self.decay_lambda = decay_lambda
        self.reinforcement = reinforcement
        self.candidate_limit = candidate_limit
        self.weights = weights or RankingWeights()

    @staticmethod
    def _fingerprint(content: str) -> str:
        normalized = " ".join(content.casefold().split())
        return hashlib.sha256(normalized.encode("utf-8")).hexdigest()

    def write(
        self,
        content: str,
        *,
        summary: str | None = None,
        category: str = "general",
        importance: float = 0.7,
        confidence: float = 0.8,
        source: str = "agent",
    ) -> WriteResult:
        content = content.strip()
        if not content:
            raise ValueError("content cannot be empty")
        importance = _bounded(importance, "importance")
        confidence = _bounded(confidence, "confidence")
        category = category.strip() or "general"
        source = source.strip() or "agent"
        if importance < 0.5:
            return WriteResult(
                saved=False,
                memory_id=None,
                reason="importance_below_threshold",
            )

        vector = self.embedding.embed(content)
        fingerprint = self._fingerprint(content)
        now = to_iso(utc_now())
        with self.database.transaction() as connection:
            existing = connection.execute(
                "SELECT id, importance, confidence FROM memories WHERE fingerprint = ?",
                (fingerprint,),
            ).fetchone()
            if existing:
                memory_id = int(existing["id"])
                connection.execute(
                    """
                    UPDATE memories
                    SET summary = COALESCE(?, summary),
                        category = ?,
                        importance = MAX(importance, ?),
                        confidence = MAX(confidence, ?),
                        source = ?,
                        embedding = ?,
                        embedding_dimension = ?,
                        embedding_model = ?,
                        updated_at = ?
                    WHERE id = ?
                    """,
                    (
                        summary,
                        category,
                        importance,
                        confidence,
                        source,
                        pack_vector(vector),
                        self.embedding.dimension,
                        self.embedding.model_name,
                        now,
                        memory_id,
                    ),
                )
                connection.execute(
                    "DELETE FROM memories_fts WHERE memory_id = ?",
                    (memory_id,),
                )
                connection.execute(
                    """
                    INSERT INTO memories_fts(memory_id, content, summary, category)
                    VALUES (?, ?, ?, ?)
                    """,
                    (memory_id, content, summary or "", category),
                )
                return WriteResult(
                    saved=True,
                    memory_id=memory_id,
                    reason="updated_existing",
                    deduplicated=True,
                )

            cursor = connection.execute(
                """
                INSERT INTO memories(
                    content, summary, category, importance, confidence,
                    embedding, embedding_dimension, embedding_model, source,
                    fingerprint, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    content,
                    summary,
                    category,
                    importance,
                    confidence,
                    pack_vector(vector),
                    self.embedding.dimension,
                    self.embedding.model_name,
                    source,
                    fingerprint,
                    now,
                    now,
                ),
            )
            memory_id = int(cursor.lastrowid)
            connection.execute(
                """
                INSERT INTO memories_fts(memory_id, content, summary, category)
                VALUES (?, ?, ?, ?)
                """,
                (memory_id, content, summary or "", category),
            )
        return WriteResult(True, memory_id, "created")

    @staticmethod
    def _to_memory(row: sqlite3.Row) -> Memory:
        return Memory(
            id=int(row["id"]),
            content=row["content"],
            summary=row["summary"],
            category=row["category"],
            importance=float(row["importance"]),
            confidence=float(row["confidence"]),
            source=row["source"],
            access_count=int(row["access_count"]),
            created_at=row["created_at"],
            updated_at=row["updated_at"],
            last_accessed_at=row["last_accessed_at"],
        )

    @staticmethod
    def _fts_query(query: str) -> str | None:
        tokens = _SEARCH_TOKEN.findall(query.casefold())[:32]
        if not tokens:
            return None
        unique = list(dict.fromkeys(tokens))
        return " OR ".join(f'"{token.replace(chr(34), chr(34) * 2)}"' for token in unique)

    def search(
        self,
        query: str,
        *,
        limit: int = 10,
        category: str | None = None,
        minimum_score: float = 0.0,
    ) -> list[SearchResult]:
        query = query.strip()
        if not query:
            raise ValueError("query cannot be empty")
        if not 1 <= limit <= 100:
            raise ValueError("limit must be between 1 and 100")
        minimum_score = _bounded(minimum_score, "minimum_score")
        query_vector = self.embedding.embed(query)
        keyword_scores: dict[int, float] = {}

        with self.database.read() as connection:
            fts_query = self._fts_query(query)
            if fts_query:
                fts_rows = connection.execute(
                    """
                    SELECT CAST(memory_id AS INTEGER) AS memory_id, bm25(memories_fts) AS rank
                    FROM memories_fts
                    WHERE memories_fts MATCH ?
                    ORDER BY rank
                    LIMIT ?
                    """,
                    (fts_query, self.candidate_limit),
                ).fetchall()
                for row in fts_rows:
                    rank = max(0.0, float(row["rank"]))
                    keyword_scores[int(row["memory_id"])] = 1.0 / (1.0 + rank)

            parameters: list[object] = []
            where = ""
            if category:
                where = "WHERE category = ?"
                parameters.append(category)
            parameters.append(self.candidate_limit)
            rows = connection.execute(
                f"""
                SELECT * FROM memories
                {where}
                ORDER BY importance DESC, updated_at DESC
                LIMIT ?
                """,
                parameters,
            ).fetchall()

            known = {int(row["id"]) for row in rows}
            extra_ids = [
                memory_id
                for memory_id in keyword_scores
                if memory_id not in known
            ]
            if extra_ids:
                placeholders = ",".join("?" for _ in extra_ids)
                extra_sql = f"SELECT * FROM memories WHERE id IN ({placeholders})"
                extra_parameters: list[object] = list(extra_ids)
                if category:
                    extra_sql += " AND category = ?"
                    extra_parameters.append(category)
                rows.extend(connection.execute(extra_sql, extra_parameters).fetchall())

        results: list[SearchResult] = []
        for row in rows:
            embedding_blob = row["embedding"]
            dimension = row["embedding_dimension"]
            semantic = 0.0
            if embedding_blob is not None and dimension is not None:
                stored = unpack_vector(embedding_blob, int(dimension))
                semantic = cosine_similarity(query_vector, stored)
            effective = effective_importance(
                float(row["importance"]),
                row["updated_at"],
                decay_lambda=self.decay_lambda,
            )
            recent = recency_score(row["updated_at"])
            keyword = keyword_scores.get(int(row["id"]), 0.0)
            score = hybrid_score(
                semantic=semantic,
                keyword=keyword,
                importance=effective,
                recency=recent,
                access_count=int(row["access_count"]),
                weights=self.weights,
            )
            if score >= minimum_score:
                results.append(
                    SearchResult(
                        memory=self._to_memory(row),
                        score=score,
                        semantic_score=semantic,
                        keyword_score=keyword,
                        effective_importance=effective,
                        recency_score=recent,
                    )
                )

        results.sort(key=lambda result: (-result.score, result.memory.id))
        selected = results[:limit]
        if selected:
            now = to_iso(utc_now())
            with self.database.transaction() as connection:
                for result in selected:
                    new_importance = reinforce(
                        result.memory.importance, self.reinforcement
                    )
                    connection.execute(
                        """
                        UPDATE memories
                        SET access_count = access_count + 1,
                            importance = ?,
                            last_accessed_at = ?
                        WHERE id = ?
                        """,
                        (new_importance, now, result.memory.id),
                    )
                    result.memory.access_count += 1
                    result.memory.importance = new_importance
                    result.memory.last_accessed_at = now
        return selected

    def get(self, memory_id: int) -> Memory | None:
        with self.database.read() as connection:
            row = connection.execute(
                "SELECT * FROM memories WHERE id = ?", (memory_id,)
            ).fetchone()
        return self._to_memory(row) if row else None

    def rebuild_index(self) -> int:
        with self.database.transaction() as connection:
            connection.execute("DELETE FROM memories_fts")
            connection.execute(
                """
                INSERT INTO memories_fts(memory_id, content, summary, category)
                SELECT id, content, COALESCE(summary, ''), category FROM memories
                """
            )
            return int(
                connection.execute("SELECT COUNT(*) FROM memories").fetchone()[0]
            )

