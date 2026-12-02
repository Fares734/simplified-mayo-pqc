"""Toy key generation for the GF(16) oil-subspace construction."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Sequence

from .gf16 import add, multiply
from .linalg import (
    Matrix,
    mat_identity,
    mat_multiply,
    mat_transpose,
    matrix_rank,
)
from .quadratic import QuadraticMap, quadratic_matrix
from .rng import RandomSource, random_field_element


V = 8
OIL = 4
N = 12
M = 6


@dataclass(frozen=True, repr=False)
class SecretKey:
    p1: tuple[tuple[int, ...], ...]
    p2: tuple[tuple[int, ...], ...]
    p3: tuple[tuple[int, ...], ...]
    oil_subspace: tuple[tuple[int, ...], ...]

    def __repr__(self) -> str:
        return "SecretKey(<redacted>)"


@dataclass(frozen=True)
class PublicKey:
    p1: tuple[tuple[int, ...], ...]
    p2: tuple[tuple[int, ...], ...]
    p3: tuple[tuple[int, ...], ...]

    def to_quadratic_map(self) -> QuadraticMap:
        if (
            len(self.p1) != M
            or len(self.p2) != M
            or len(self.p3) != M
        ):
            raise ValueError("public key must contain exactly six equations")
        if any(
            len(component) != V
            or any(len(row) != V for row in component)
            for component in self.p1
        ):
            raise ValueError("P1 blocks must each have dimensions 8 by 8")
        if any(
            len(component) != V
            or any(len(row) != OIL for row in component)
            for component in self.p2
        ):
            raise ValueError("P2 blocks must each have dimensions 8 by 4")
        if any(
            len(component) != OIL
            or any(len(row) != OIL for row in component)
            for component in self.p3
        ):
            raise ValueError("P3 blocks must each have dimensions 4 by 4")

        public_matrices: list[list[list[int]]] = []
        for component in range(M):
            block: list[list[int]] = [[0 for _ in range(N)] for _ in range(N)]
            p1 = self.p1[component]
            p2 = self.p2[component]
            p3 = self.p3[component]
            for i in range(V):
                for j in range(V):
                    block[i][j] = p1[i][j]
                for j in range(OIL):
                    block[i][V + j] = p2[i][j]
            for i in range(OIL):
                for j in range(OIL):
                    block[V + i][V + j] = p3[i][j]
            public_matrices.append(block)
        matrices = quadratic_matrix(N, public_matrices)
        return QuadraticMap(M, N, matrices)


@dataclass(frozen=True)
class KeyPair:
    public: PublicKey
    secret: SecretKey


def random_invertible_matrix(
    size: int,
    rng: RandomSource | None = None,
) -> Matrix:
    """Generate an invertible GF(16) matrix using random row additions."""
    from .linalg import mat_invert

    matrix = mat_identity(size)
    for i in range(size):
        for j in range(size):
            if i != j and random_field_element(rng) & 1:
                matrix[i] = [add(a, b) for a, b in zip(matrix[i], matrix[j])]
    for i in range(size):
        for j in range(i + 1, size):
            if random_field_element(rng) & 1:
                matrix[i], matrix[j] = matrix[j], matrix[i]
    mat_invert(matrix)
    return matrix


def _derive_p3(p1: Matrix, p2: Matrix, oil: Matrix) -> Matrix:
    """Derive P3 so that P(O*x,x)=0 for every x in GF(16)^o."""
    left = mat_multiply(mat_transpose(oil), p1)
    first = mat_multiply(left, oil)
    second = mat_multiply(mat_transpose(oil), p2)

    # Convert the quadratic symmetric form to upper-triangular coefficients.
    result = [[0 for _ in range(OIL)] for _ in range(OIL)]
    for i in range(OIL):
        for j in range(i, OIL):
            value = first[i][j]
            if i != j:
                value = add(value, first[j][i])
                value = add(value, second[i][j])
                value = add(value, second[j][i])
            else:
                value = add(value, second[i][j])
            result[i][j] = value
    return result


def _generate_full_rank_oil(rng: RandomSource | None = None) -> Matrix:
    """Generate an 8x4 oil-subspace matrix with guaranteed column rank 4."""
    for _ in range(256):
        oil = [
            [random_field_element(rng) for _ in range(OIL)]
            for _ in range(V)
        ]
        if matrix_rank(oil) == OIL:
            return oil
    raise RuntimeError("could not generate a full-rank oil-subspace matrix")


def generate_keypair(rng: RandomSource | None = None) -> KeyPair:
    """Generate a toy key pair; by default all randomness comes from secrets."""
    oil = _generate_full_rank_oil(rng)
    p1_components: list[tuple[tuple[int, ...], ...]] = []
    p2_components: list[tuple[tuple[int, ...], ...]] = []
    p3_components: list[tuple[tuple[int, ...], ...]] = []

    for _ in range(M):
        p1 = [[0 for _ in range(V)] for _ in range(V)]
        for i in range(V):
            for j in range(i, V):
                p1[i][j] = random_field_element(rng)

        p2 = [
            [random_field_element(rng) for _ in range(OIL)]
            for _ in range(V)
        ]
        p3 = _derive_p3(p1, p2, oil)

        p1_components.append(tuple(tuple(row) for row in p1))
        p2_components.append(tuple(tuple(row) for row in p2))
        p3_components.append(tuple(tuple(row) for row in p3))

    public = PublicKey(
        p1=tuple(p1_components),
        p2=tuple(p2_components),
        p3=tuple(p3_components),
    )
    secret = SecretKey(
        p1=public.p1,
        p2=public.p2,
        p3=public.p3,
        oil_subspace=tuple(tuple(row) for row in oil),
    )
    return KeyPair(public=public, secret=secret)


def evaluate_public_on_oil(
    public: PublicKey,
    secret: SecretKey,
    oil_vector: Sequence[int],
) -> list[int]:
    if len(oil_vector) != OIL:
        raise ValueError("oil vector has wrong dimension")
    vinegar = mat_vector_secret(secret.oil_subspace, oil_vector)
    vector = vinegar + list(oil_vector)
    return public.to_quadratic_map().evaluate(vector)


def evaluate_secret_oil_subspace(
    public: PublicKey,
    secret: SecretKey,
    oil_vector: Sequence[int] = (1, 2, 4, 8),
) -> list[int]:
    """Evaluate every public equation at the secret oil-subspace point."""
    return evaluate_public_on_oil(public, secret, oil_vector)


def mat_vector_secret(oil: tuple[tuple[int, ...], ...], oil_vector: Sequence[int]) -> list[int]:
    if len(oil) != V or any(len(row) != OIL for row in oil):
        raise ValueError("oil-subspace matrix must have dimensions 8 by 4")
    if len(oil_vector) != OIL:
        raise ValueError("oil vector has wrong dimension")
    result: list[int] = []
    for row in oil:
        value = 0
        for coefficient, element in zip(row, oil_vector):
            value = add(value, multiply(coefficient, element))
        result.append(value)
    return result
