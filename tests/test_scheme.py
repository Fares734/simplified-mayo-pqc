from dataclasses import replace
from hashlib import shake_256
from random import Random

import pytest

from simplified_mayo.gf16 import add, multiply
from simplified_mayo.keys import N, OIL, V, generate_keypair
from simplified_mayo.linalg import LinearSolveResult, SolveStatus
from simplified_mayo.scheme import (
    SIGNATURE_HEADER_BYTES,
    Signature,
    SigningError,
    UnsupportedConfigurationError,
    sign,
)
from simplified_mayo.verification import verify


class _DeterministicTestRandomSource:
    def __init__(self, seed: int) -> None:
        self._random = Random(seed)

    def randbelow(self, upper_bound: int) -> int:
        return self._random.randrange(upper_bound)

    def token_bytes(self, length: int) -> bytes:
        return self._random.getrandbits(length * 8).to_bytes(length, "big")


def _reference_challenge(message: bytes, salt: bytes, k: int):
    digest = shake_256(
        b"EDU-MAYO/message/v1" + len(message).to_bytes(8, "big") + message
    ).digest(32)
    count = 6 + k * 6 * 12
    raw = shake_256(
        b"EDU-MAYO/challenge/v1" + bytes((k,)) + digest + salt
    ).digest(count // 2)
    nibbles = []
    for byte in raw:
        nibbles.append(byte & 0x0F)
        nibbles.append(byte >> 4)
    target = nibbles[:6]
    offset = 6
    linear_maps = []
    for _ in range(k):
        linear_map = []
        for _ in range(6):
            linear_map.append(nibbles[offset : offset + 12])
            offset += 12
        linear_maps.append(linear_map)
    return target, linear_maps


def _reference_component(public, component: int, vector: tuple[int, ...]) -> int:
    vinegar = vector[:V]
    oil = vector[V:]
    value = 0
    for i in range(V):
        for j in range(i, V):
            value = add(
                value,
                multiply(
                    public.p1[component][i][j],
                    multiply(vinegar[i], vinegar[j]),
                ),
            )
        for j in range(OIL):
            value = add(
                value,
                multiply(
                    public.p2[component][i][j],
                    multiply(vinegar[i], oil[j]),
                ),
            )
    for i in range(OIL):
        for j in range(i, OIL):
            value = add(
                value,
                multiply(
                    public.p3[component][i][j],
                    multiply(oil[i], oil[j]),
                ),
            )
    return value


def _reference_polar(public, component: int, left, right) -> int:
    coefficient = [[0 for _ in range(N)] for _ in range(N)]
    for i in range(V):
        for j in range(i, V):
            coefficient[i][j] = public.p1[component][i][j]
        for j in range(OIL):
            coefficient[i][V + j] = public.p2[component][i][j]
    for i in range(OIL):
        for j in range(i, OIL):
            coefficient[V + i][V + j] = public.p3[component][i][j]

    value = 0
    for i in range(N):
        for j in range(i + 1, N):
            value = add(
                value,
                multiply(
                    coefficient[i][j],
                    add(
                        multiply(left[i], right[j]),
                        multiply(left[j], right[i]),
                    ),
                ),
            )
    return value


_K2_COEFFICIENTS = (
    (7, 6, 15),
    (6, 7, 2),
    (13, 11, 12),
    (11, 13, 5),
    (9, 14, 10),
    (14, 9, 4),
)
_K3_COEFFICIENTS = (
    (7, 6, 15, 2, 12, 5),
    (6, 7, 2, 15, 5, 12),
    (13, 11, 12, 5, 15, 2),
    (11, 13, 5, 12, 2, 15),
    (9, 14, 10, 4, 3, 8),
    (14, 9, 4, 10, 8, 3),
)
_K4_COEFFICIENTS = (
    (7, 6, 15, 2, 12, 5, 10, 4, 3, 8),
    (6, 7, 2, 15, 5, 12, 4, 10, 8, 3),
    (13, 11, 12, 5, 15, 2, 3, 8, 10, 4),
    (11, 13, 5, 12, 2, 15, 8, 3, 4, 10),
    (9, 14, 10, 4, 3, 8, 15, 2, 12, 5),
    (14, 9, 4, 10, 8, 3, 2, 15, 5, 12),
)


def _independent_signature_relation(message: bytes, encoded: bytes, public) -> bool:
    signature = Signature.decode(encoded)
    k = signature.k
    target, linear_maps = _reference_challenge(message, signature.salt, k)
    schedule = (
        _K2_COEFFICIENTS
        if k == 2
        else _K3_COEFFICIENTS
        if k == 3
        else _K4_COEFFICIENTS
    )
    pairs = [(i, i) for i in range(k)]
    pairs.extend((i, j) for i in range(k) for j in range(i + 1, k))

    for equation in range(6):
        value = 0
        for term_index, (left_index, right_index) in enumerate(pairs):
            if left_index == right_index:
                term = _reference_component(
                    public,
                    equation,
                    signature.vectors[left_index],
                )
            else:
                term = _reference_polar(
                    public,
                    equation,
                    signature.vectors[left_index],
                    signature.vectors[right_index],
                )
            value = add(
                value,
                multiply(schedule[equation][term_index], term),
            )
        for vector_index, vector in enumerate(signature.vectors):
            for coordinate in range(N):
                value = add(
                    value,
                    multiply(
                        linear_maps[vector_index][equation][coordinate],
                        vector[coordinate],
                    ),
                )
        if value != target[equation]:
            return False
    return True


@pytest.mark.parametrize("k", [2, 3, 4])
def test_valid_signature_verifies_and_matches_independent_equation(k: int) -> None:
    keypair = generate_keypair(_DeterministicTestRandomSource(100 + k))
    message = b"educational signature"
    signature = sign(
        message,
        keypair.secret,
        k=k,
        rng=_DeterministicTestRandomSource(500 + k),
    )
    assert verify(message, signature, keypair.public)
    assert _independent_signature_relation(message, signature, keypair.public)


@pytest.mark.parametrize("k", [2, 3, 4])
@pytest.mark.parametrize("message", [b"", b"\x00\xff\x10\x80binary"])
def test_empty_and_binary_messages(k: int, message: bytes) -> None:
    keypair = generate_keypair(_DeterministicTestRandomSource(200 + k))
    signature = sign(
        message,
        keypair.secret,
        k=k,
        rng=_DeterministicTestRandomSource(600 + k + len(message)),
    )
    assert verify(message, signature, keypair.public)


@pytest.mark.parametrize("k", [2, 3, 4])
def test_modified_message_and_signature_are_rejected(k: int) -> None:
    keypair = generate_keypair(_DeterministicTestRandomSource(300 + k))
    message = b"original"
    signature = sign(
        message,
        keypair.secret,
        k=k,
        rng=_DeterministicTestRandomSource(700 + k),
    )
    changed = bytearray(signature)
    changed[SIGNATURE_HEADER_BYTES] ^= 0x01
    changed_salt = bytearray(signature)
    changed_salt[-1] ^= 0x01
    assert not verify(message + b"!", signature, keypair.public)
    assert not verify(message, bytes(changed), keypair.public)
    assert not verify(message, bytes(changed_salt), keypair.public)


@pytest.mark.parametrize("k", [2, 3, 4])
def test_malformed_signatures_are_rejected(k: int) -> None:
    keypair = generate_keypair(_DeterministicTestRandomSource(400 + k))
    message = b"format"
    signature = sign(
        message,
        keypair.secret,
        k=k,
        rng=_DeterministicTestRandomSource(800 + k),
    )
    assert not verify(message, signature[:-1], keypair.public)
    assert not verify(message, signature + b"\x00", keypair.public)
    assert not verify(message, b"BAD!" + signature[4:], keypair.public)
    assert not verify(message, signature[:4] + b"\x02" + signature[5:], keypair.public)
    invalid_k = 5 if k == 4 else 4
    assert not verify(
        message,
        signature[:5] + bytes((invalid_k,)) + signature[6:],
        keypair.public,
    )
    assert not verify(message, "not bytes", keypair.public)  # type: ignore[arg-type]


@pytest.mark.parametrize("k", [2, 3, 4])
def test_wrong_public_key_is_rejected(k: int) -> None:
    signer = generate_keypair(_DeterministicTestRandomSource(500 + k))
    other = generate_keypair(_DeterministicTestRandomSource(900 + k))
    message = b"wrong key"
    signature = sign(
        message,
        signer.secret,
        k=k,
        rng=_DeterministicTestRandomSource(1000 + k),
    )
    assert not verify(message, signature, other.public)


def test_malformed_public_key_shape_is_rejected() -> None:
    keypair = generate_keypair(_DeterministicTestRandomSource(550))
    message = b"invalid public key"
    signature = sign(
        message,
        keypair.secret,
        k=2,
        rng=_DeterministicTestRandomSource(1050),
    )
    assert not verify(message, signature, replace(keypair.public, p1=()))


@pytest.mark.parametrize("k", [2, 3, 4])
def test_under_determined_solution_is_accepted_by_signer(k: int, monkeypatch) -> None:
    from simplified_mayo import scheme

    original_solver = scheme.solve_linear_system
    statuses = []

    def recording_solver(matrix, target):
        result = original_solver(matrix, target)
        statuses.append(result.status)
        return result

    monkeypatch.setattr(scheme, "solve_linear_system", recording_solver)
    keypair = generate_keypair(_DeterministicTestRandomSource(600 + k))
    message = b"free variables are allowed"
    signature = sign(
        message,
        keypair.secret,
        k=k,
        rng=_DeterministicTestRandomSource(1100 + k),
    )
    assert statuses == [SolveStatus.UNDERDETERMINED]
    assert verify(message, signature, keypair.public)


def test_signing_retries_inconsistent_sampling(monkeypatch) -> None:
    from simplified_mayo import scheme

    original_solver = scheme.solve_linear_system
    calls = 0

    def retry_once(matrix, target):
        nonlocal calls
        calls += 1
        if calls == 1:
            return LinearSolveResult(
                SolveStatus.INCONSISTENT,
                None,
                rank=5,
                rank_augmented=6,
            )
        return original_solver(matrix, target)

    monkeypatch.setattr(scheme, "solve_linear_system", retry_once)
    keypair = generate_keypair(_DeterministicTestRandomSource(700))
    message = b"retry"
    signature = scheme.sign(
        message,
        keypair.secret,
        k=2,
        rng=_DeterministicTestRandomSource(1200),
        max_attempts=2,
    )
    assert calls == 2
    assert verify(message, signature, keypair.public)


def test_signing_exhausted_retries_and_unsupported_k_are_explicit(monkeypatch) -> None:
    from simplified_mayo import scheme

    keypair = generate_keypair(_DeterministicTestRandomSource(800))
    monkeypatch.setattr(
        scheme,
        "solve_linear_system",
        lambda matrix, target: LinearSolveResult(
            SolveStatus.INCONSISTENT,
            None,
            rank=0,
            rank_augmented=1,
        ),
    )
    with pytest.raises(SigningError):
        sign(
            b"no solution",
            keypair.secret,
            k=2,
            rng=_DeterministicTestRandomSource(1300),
            max_attempts=2,
        )
    with pytest.raises(UnsupportedConfigurationError):
        sign(b"unsupported", keypair.secret, k=5)


def test_deterministic_signing_is_reproducible() -> None:
    keypair = generate_keypair(_DeterministicTestRandomSource(900))
    first = sign(
        b"repeatable",
        keypair.secret,
        k=3,
        rng=_DeterministicTestRandomSource(1400),
    )
    repeated = sign(
        b"repeatable",
        keypair.secret,
        k=3,
        rng=_DeterministicTestRandomSource(1400),
    )
    assert first == repeated
