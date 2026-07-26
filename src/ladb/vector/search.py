"""Portable storage and comparison of floating-point embeddings."""

from __future__ import annotations

from array import array
import math
import sys


def pack_vector(vector: list[float]) -> bytes:
    values = array("f", vector)
    if sys.byteorder != "little":
        values.byteswap()
    return values.tobytes()


def unpack_vector(value: bytes, dimension: int) -> list[float]:
    values = array("f")
    values.frombytes(value)
    if sys.byteorder != "little":
        values.byteswap()
    if len(values) != dimension:
        raise ValueError(
            f"stored vector has dimension {len(values)}, expected {dimension}"
        )
    return values.tolist()


def cosine_similarity(left: list[float], right: list[float]) -> float:
    if len(left) != len(right):
        return 0.0
    dot = sum(a * b for a, b in zip(left, right, strict=True))
    left_norm = math.sqrt(sum(value * value for value in left))
    right_norm = math.sqrt(sum(value * value for value in right))
    if not left_norm or not right_norm:
        return 0.0
    return max(-1.0, min(1.0, dot / (left_norm * right_norm)))

