"""Cryptographically secure random generation helpers."""

from __future__ import annotations

import secrets
from typing import Protocol


class RandomSource(Protocol):
    """Minimal injectable source; production callers should use the default."""

    def randbelow(self, upper_bound: int) -> int: ...

    def token_bytes(self, length: int) -> bytes: ...


def random_field_element(rng: RandomSource | None = None) -> int:
    """Return a field element using OS randomness unless a source is injected."""
    value = secrets.randbelow(16) if rng is None else rng.randbelow(16)
    if (
        not isinstance(value, int)
        or isinstance(value, bool)
        or not 0 <= value < 16
    ):
        raise ValueError("random source returned a value outside the requested range")
    return value


def random_field_vector(
    length: int,
    rng: RandomSource | None = None,
) -> list[int]:
    if not isinstance(length, int) or isinstance(length, bool):
        raise TypeError("length must be an integer")
    if length < 0:
        raise ValueError("length must be nonnegative")
    return [random_field_element(rng) for _ in range(length)]


def random_bytes(length: int, rng: RandomSource | None = None) -> bytes:
    if not isinstance(length, int) or isinstance(length, bool):
        raise TypeError("length must be an integer")
    if length < 0:
        raise ValueError("length must be nonnegative")
    result = secrets.token_bytes(length) if rng is None else rng.token_bytes(length)
    if not isinstance(result, bytes) or len(result) != length:
        raise ValueError("random source returned an incorrect byte count")
    return result
