"""Domain-separated message and challenge derivation for the toy scheme."""

from __future__ import annotations

from dataclasses import dataclass
from hashlib import shake_256

from .gf16 import unpack_nibbles
from .keys import M, N


DIGEST_BYTES = 32
SALT_BYTES = 16
MESSAGE_DOMAIN = b"EDU-MAYO/message/v1"
CHALLENGE_DOMAIN = b"EDU-MAYO/challenge/v1"


@dataclass(frozen=True)
class Challenge:
    target: tuple[int, ...]
    linear_maps: tuple[tuple[tuple[int, ...], ...], ...]


def message_digest(message: bytes) -> bytes:
    """Hash a byte message with an unambiguous length-prefixed transcript."""
    if not isinstance(message, bytes):
        raise TypeError("message must be bytes")
    transcript = MESSAGE_DOMAIN + len(message).to_bytes(8, "big") + message
    return shake_256(transcript).digest(DIGEST_BYTES)


def derive_challenge(
    digest: bytes,
    salt: bytes,
    k: int,
) -> Challenge:
    """Derive the target and k linear maps from the public transcript."""
    if not isinstance(digest, bytes) or len(digest) != DIGEST_BYTES:
        raise ValueError("message digest must contain 32 bytes")
    if not isinstance(salt, bytes) or len(salt) != SALT_BYTES:
        raise ValueError("salt must contain 16 bytes")
    if k not in (2, 3, 4):
        raise ValueError("the MAYO-style educational mode supports k=2, k=3, or k=4")

    field_elements = M + k * M * N
    stream_bytes = shake_256(
        CHALLENGE_DOMAIN + bytes((k,)) + digest + salt
    ).digest((field_elements + 1) // 2)
    values = unpack_nibbles(stream_bytes, field_elements)
    target = tuple(values[:M])

    maps: list[tuple[tuple[int, ...], ...]] = []
    offset = M
    for _ in range(k):
        rows: list[tuple[int, ...]] = []
        for _ in range(M):
            rows.append(tuple(values[offset : offset + N]))
            offset += N
        maps.append(tuple(rows))

    return Challenge(target=target, linear_maps=tuple(maps))
