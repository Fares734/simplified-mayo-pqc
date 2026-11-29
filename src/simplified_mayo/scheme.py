"""Signing and verification for the educational GF(16) MAYO-style scheme."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Sequence

from .gf16 import add, multiply, pack_nibbles, unpack_nibbles
from .hashing import Challenge, SALT_BYTES, derive_challenge, message_digest
from .keys import M, N, OIL, V, PublicKey, SecretKey
from .linalg import LinearSolveResult, Matrix, SolveStatus, solve_linear_system
from .quadratic import QuadraticMap
from .rng import RandomSource, random_bytes, random_field_vector
from .whipping import WhippingSchedule, whipping_schedule


SIGNATURE_MAGIC = b"EDUS"
SIGNATURE_VERSION = 1
SIGNATURE_HEADER_BYTES = len(SIGNATURE_MAGIC) + 2


class UnsupportedConfigurationError(ValueError):
    """Raised when a requested k has no educational whipping schedule."""


class SigningError(RuntimeError):
    """Raised when signing cannot find a consistent oil assignment."""


@dataclass(frozen=True)
class Signature:
    k: int
    vectors: tuple[tuple[int, ...], ...]
    salt: bytes

    def encode(self) -> bytes:
        if self.k not in (2, 3) or len(self.vectors) != self.k:
            raise ValueError("signature has an unsupported k or vector count")
        if any(len(vector) != N for vector in self.vectors):
            raise ValueError("signature vector has the wrong dimension")
        if not isinstance(self.salt, bytes) or len(self.salt) != SALT_BYTES:
            raise ValueError("signature salt has the wrong length")
        payload = pack_nibbles(
            [element for vector in self.vectors for element in vector]
        )
        return (
            SIGNATURE_MAGIC
            + bytes((SIGNATURE_VERSION, self.k))
            + payload
            + self.salt
        )

    @classmethod
    def decode(cls, encoded: bytes) -> Signature:
        if not isinstance(encoded, bytes):
            raise TypeError("encoded signature must be bytes")
        if len(encoded) < SIGNATURE_HEADER_BYTES + SALT_BYTES:
            raise ValueError("signature is truncated")
        if encoded[: len(SIGNATURE_MAGIC)] != SIGNATURE_MAGIC:
            raise ValueError("signature magic is invalid")
        if encoded[len(SIGNATURE_MAGIC)] != SIGNATURE_VERSION:
            raise ValueError("signature version is unsupported")
        k = encoded[len(SIGNATURE_MAGIC) + 1]
        if k not in (2, 3):
            raise ValueError("signature k is unsupported")

        payload_elements = k * N
        payload_bytes = (payload_elements + 1) // 2
        expected_length = SIGNATURE_HEADER_BYTES + payload_bytes + SALT_BYTES
        if len(encoded) != expected_length:
            raise ValueError("signature has an invalid length")

        payload_start = SIGNATURE_HEADER_BYTES
        payload_end = payload_start + payload_bytes
        elements = unpack_nibbles(
            encoded[payload_start:payload_end],
            payload_elements,
        )
        vectors = tuple(
            tuple(elements[index * N : (index + 1) * N])
            for index in range(k)
        )
        return cls(k=k, vectors=vectors, salt=encoded[payload_end:])


def _secret_public_key(secret: SecretKey) -> PublicKey:
    if len(secret.oil_subspace) != V or any(
        len(row) != OIL for row in secret.oil_subspace
    ):
        raise ValueError("secret oil-subspace matrix must have dimensions 8 by 4")
    for row in secret.oil_subspace:
        for element in row:
            add(element, 0)
    return PublicKey(p1=secret.p1, p2=secret.p2, p3=secret.p3)


def _whipped_evaluate(
    public_map: QuadraticMap,
    vectors: Sequence[Sequence[int]],
    schedule: WhippingSchedule,
) -> list[int]:
    if schedule.coefficients is None or len(vectors) != schedule.k:
        raise ValueError("whipping schedule is unavailable for these vectors")
    terms: list[list[int]] = [
        public_map.evaluate(vectors[index])
        for index in range(schedule.k)
    ]
    values = [
        public_map.polar(vectors[left], vectors[right])
        for left, right in schedule.terms[schedule.k :]
    ]
    term_values: list[list[int]] = [
        terms[index] for index in range(schedule.k)
    ] + values
    output = [0] * schedule.m
    for row in range(schedule.m):
        for column, term_value in enumerate(term_values):
            output[row] = add(
                output[row],
                multiply(schedule.coefficients[row][column], term_value[row]),
            )
    return output


def _relation_value(
    public_map: QuadraticMap,
    vectors: Sequence[Sequence[int]],
    schedule: WhippingSchedule,
    challenge: Challenge,
) -> list[int]:
    result = _whipped_evaluate(public_map, vectors, schedule)
    for vector_index, vector in enumerate(vectors):
        linear_map = challenge.linear_maps[vector_index]
        for row in range(M):
            for coordinate in range(N):
                result[row] = add(
                    result[row],
                    multiply(linear_map[row][coordinate], vector[coordinate]),
                )
    return result


def _signing_linear_system(
    secret: SecretKey,
    public_map: QuadraticMap,
    vinegars: Sequence[Sequence[int]],
    schedule: WhippingSchedule,
    challenge: Challenge,
) -> tuple[Matrix, list[int]]:
    baseline = [
        list(vinegar) + [0] * OIL
        for vinegar in vinegars
    ]
    base_value = _relation_value(public_map, baseline, schedule, challenge)
    variable_count = schedule.k * OIL
    matrix = [[0 for _ in range(variable_count)] for _ in range(M)]
    oil_matrix = secret.oil_subspace

    for vector_index in range(schedule.k):
        for oil_index in range(OIL):
            oil_direction = [
                oil_matrix[coordinate][oil_index]
                for coordinate in range(V)
            ] + [
                1 if coordinate == oil_index else 0
                for coordinate in range(OIL)
            ]
            changed = [vector[:] for vector in baseline]
            changed[vector_index] = [
                add(value, direction)
                for value, direction in zip(
                    changed[vector_index],
                    oil_direction,
                )
            ]
            column_value = _relation_value(
                public_map,
                changed,
                schedule,
                challenge,
            )
            column = vector_index * OIL + oil_index
            for equation in range(M):
                matrix[equation][column] = add(
                    column_value[equation],
                    base_value[equation],
                )

    target = [
        add(challenge.target[equation], base_value[equation])
        for equation in range(M)
    ]
    return matrix, target


def _signature_vectors(
    secret: SecretKey,
    vinegars: Sequence[Sequence[int]],
    oil_solution: Sequence[int],
    k: int,
) -> tuple[tuple[int, ...], ...]:
    vectors: list[tuple[int, ...]] = []
    for vector_index in range(k):
        oils = oil_solution[vector_index * OIL : (vector_index + 1) * OIL]
        public_vinegar = []
        for coordinate in range(V):
            value = vinegars[vector_index][coordinate]
            for oil_index in range(OIL):
                value = add(
                    value,
                    multiply(
                        secret.oil_subspace[coordinate][oil_index],
                        oils[oil_index],
                    ),
                )
            public_vinegar.append(value)
        vectors.append(tuple(public_vinegar + list(oils)))
    return tuple(vectors)


def _require_supported_k(k: int) -> WhippingSchedule:
    if not isinstance(k, int) or isinstance(k, bool):
        raise ValueError("k must be 2 or 3")
    schedule = whipping_schedule(k) if k in (2, 3, 4) else None
    if schedule is None or schedule.coefficients is None:
        raise UnsupportedConfigurationError(
            "signing is supported only for k=2 or k=3; k=4 needs 10 terms "
            "but m=6"
        )
    return schedule


def sign(
    message: bytes,
    secret: SecretKey,
    *,
    k: int = 2,
    rng: RandomSource | None = None,
    max_attempts: int = 128,
) -> bytes:
    """Sign bytes using the educational relation and an OS-random salt."""
    if not isinstance(message, bytes):
        raise TypeError("message must be bytes")
    if not isinstance(secret, SecretKey):
        raise TypeError("secret must be a SecretKey")
    if (
        not isinstance(max_attempts, int)
        or isinstance(max_attempts, bool)
        or max_attempts < 1
    ):
        raise ValueError("max_attempts must be a positive integer")
    schedule = _require_supported_k(k)
    public_map = _secret_public_key(secret).to_quadratic_map()
    digest = message_digest(message)
    salt = random_bytes(SALT_BYTES, rng)
    challenge = derive_challenge(digest, salt, k)

    for _ in range(max_attempts):
        vinegars = [
            random_field_vector(V, rng)
            for _ in range(k)
        ]
        matrix, target = _signing_linear_system(
            secret,
            public_map,
            vinegars,
            schedule,
            challenge,
        )
        solved: LinearSolveResult = solve_linear_system(matrix, target)
        if solved.status == SolveStatus.INCONSISTENT:
            continue
        if solved.solution is None:
            raise ArithmeticError("consistent solver result omitted its solution")

        vectors = _signature_vectors(secret, vinegars, solved.solution, k)
        if _relation_value(public_map, vectors, schedule, challenge) != list(
            challenge.target
        ):
            raise ArithmeticError("signing solution failed relation re-evaluation")
        return Signature(k=k, vectors=vectors, salt=salt).encode()

    raise SigningError(
        f"no consistent signing system found in {max_attempts} attempts"
    )


