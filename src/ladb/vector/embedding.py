"""Pluggable embeddings with a deterministic, dependency-free offline default."""

from __future__ import annotations

from collections.abc import Sequence
import hashlib
import math
import re
from typing import Protocol, runtime_checkable

_TOKEN_PATTERN = re.compile(r"[A-Za-z0-9_]+|[\u3400-\u9fff]", re.UNICODE)


@runtime_checkable
class EmbeddingProvider(Protocol):
    """Interface implemented by local or externally supplied embedding models."""

    @property
    def dimension(self) -> int: ...

    @property
    def model_name(self) -> str: ...

    def embed(self, text: str) -> list[float]: ...

    def embed_many(self, texts: Sequence[str]) -> list[list[float]]: ...


class HashEmbedding:
    """Signed feature hashing over word/CJK unigrams and adjacent bigrams."""

    def __init__(self, dimension: int = 256):
        if dimension < 32:
            raise ValueError("dimension must be at least 32")
        self._dimension = dimension

    @property
    def dimension(self) -> int:
        return self._dimension

    @property
    def model_name(self) -> str:
        return f"ladb-hash-v1-{self.dimension}"

    @staticmethod
    def _tokens(text: str) -> list[str]:
        tokens = [token.casefold() for token in _TOKEN_PATTERN.findall(text)]
        bigrams = [
            f"{left}\x1f{right}" for left, right in zip(tokens, tokens[1:], strict=False)
        ]
        return tokens + bigrams

    def embed(self, text: str) -> list[float]:
        vector = [0.0] * self.dimension
        tokens = self._tokens(text)
        if not tokens:
            return vector
        for token in tokens:
            digest = hashlib.blake2b(
                token.encode("utf-8"), digest_size=16, person=b"LADB-embed-v1"
            ).digest()
            index = int.from_bytes(digest[:8], "little") % self.dimension
            sign = 1.0 if digest[8] & 1 else -1.0
            vector[index] += sign
        magnitude = math.sqrt(sum(value * value for value in vector))
        if magnitude:
            vector = [value / magnitude for value in vector]
        return vector

    def embed_many(self, texts: Sequence[str]) -> list[list[float]]:
        return [self.embed(text) for text in texts]


class SentenceTransformerEmbedding:
    """Optional local sentence-transformers adapter.

    The model is loaded lazily and may be pointed at a local model directory. LADB
    never downloads a model on its own.
    """

    def __init__(self, model_name_or_path: str):
        self._model_name = model_name_or_path
        self._model = None

    def _load(self):
        if self._model is None:
            try:
                from sentence_transformers import SentenceTransformer
            except ImportError as exc:
                raise RuntimeError(
                    "install LADB with the sentence-transformers extra"
                ) from exc
            self._model = SentenceTransformer(
                self._model_name, local_files_only=True
            )
        return self._model

    @property
    def dimension(self) -> int:
        return int(self._load().get_sentence_embedding_dimension())

    @property
    def model_name(self) -> str:
        return self._model_name

    def embed(self, text: str) -> list[float]:
        result = self._load().encode(
            text, normalize_embeddings=True, convert_to_numpy=True
        )
        return [float(value) for value in result]

    def embed_many(self, texts: Sequence[str]) -> list[list[float]]:
        result = self._load().encode(
            list(texts), normalize_embeddings=True, convert_to_numpy=True
        )
        return [[float(value) for value in row] for row in result]


def create_embedding(
    provider: str, *, dimension: int = 256
) -> EmbeddingProvider:
    normalized = provider.strip()
    if normalized.casefold() == "hash":
        return HashEmbedding(dimension)
    if normalized.startswith("sentence-transformers:"):
        model_path = normalized.partition(":")[2].strip()
        if not model_path:
            raise ValueError("sentence-transformers provider needs a local model path")
        return SentenceTransformerEmbedding(model_path)
    raise ValueError(f"unknown embedding provider: {provider}")

