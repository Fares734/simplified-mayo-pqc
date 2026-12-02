from hashlib import shake_256

import pytest

from simplified_mayo.hashing import (
    CHALLENGE_DOMAIN,
    DIGEST_BYTES,
    MESSAGE_DOMAIN,
    SALT_BYTES,
    derive_challenge,
    message_digest,
)


def test_message_digest_has_length_separated_domain() -> None:
    message = b"\x00MAYO\xff"
    expected = shake_256(
        MESSAGE_DOMAIN + len(message).to_bytes(8, "big") + message
    ).digest(DIGEST_BYTES)
    assert message_digest(message) == expected
    assert message_digest(b"") != message_digest(b"\x00")


@pytest.mark.parametrize("k", [2, 3, 4])
def test_challenge_shape_and_transcript(k: int) -> None:
    digest = bytes(range(DIGEST_BYTES))
    salt = bytes(range(SALT_BYTES))
    actual = derive_challenge(digest, salt, k)

    field_count = 6 + k * 6 * 12
    raw = shake_256(
        CHALLENGE_DOMAIN + bytes((k,)) + digest + salt
    ).digest(field_count // 2)
    values: list[int] = []
    for byte in raw:
        values.extend((byte & 0x0F, byte >> 4))

    assert actual.target == tuple(values[:6])
    assert len(actual.linear_maps) == k
    assert all(
        len(matrix) == 6 and all(len(row) == 12 for row in matrix)
        for matrix in actual.linear_maps
    )
    assert tuple(
        element for matrix in actual.linear_maps for row in matrix for element in row
    ) == tuple(values[6:])


def test_challenge_rejects_bad_transcripts_and_k() -> None:
    with pytest.raises(TypeError):
        message_digest("not bytes")  # type: ignore[arg-type]
    with pytest.raises(ValueError):
        derive_challenge(b"short", bytes(SALT_BYTES), 2)
    with pytest.raises(ValueError):
        derive_challenge(bytes(DIGEST_BYTES), b"short", 2)
    with pytest.raises(ValueError):
        derive_challenge(bytes(DIGEST_BYTES), bytes(SALT_BYTES), 5)
