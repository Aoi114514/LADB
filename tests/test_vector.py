from __future__ import annotations

import math

import pytest

from ladb.vector.embedding import HashEmbedding, create_embedding
from ladb.vector.search import cosine_similarity, pack_vector, unpack_vector


def test_hash_embedding_is_deterministic_and_normalized():
    provider = HashEmbedding(64)
    left = provider.embed("Procedural DAG generation")
    right = provider.embed("Procedural DAG generation")
    assert left == right
    assert math.isclose(sum(value * value for value in left), 1.0)
    assert cosine_similarity(left, right) == pytest.approx(1.0)


def test_hash_embedding_handles_chinese_and_empty_text():
    provider = HashEmbedding(64)
    assert any(provider.embed("程序生成 有向无环图"))
    assert provider.embed("") == [0.0] * 64


def test_vector_round_trip():
    vector = [0.1, -0.5, 1.0]
    restored = unpack_vector(pack_vector(vector), 3)
    assert restored == pytest.approx(vector)
    with pytest.raises(ValueError):
        unpack_vector(pack_vector(vector), 2)


def test_embedding_factory_rejects_unknown_provider():
    assert isinstance(create_embedding("hash", dimension=64), HashEmbedding)
    with pytest.raises(ValueError, match="unknown embedding"):
        create_embedding("remote-api", dimension=64)

