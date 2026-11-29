"""Quadratic maps, polar forms, and the toy oil-subspace construction."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Sequence

from .gf16 import add, multiply
from .linalg import Matrix, Vector


@dataclass(frozen=True)
class QuadraticMap:
    """A homogeneous quadratic map represented by upper-triangle matrices."""

    m: int
    n: int
    matrices: tuple[tuple[tuple[int, ...], ...], ...]

    def __post_init__(self) -> None:
        if (
            not isinstance(self.m, int)
            or isinstance(self.m, bool)
            or self.m != len(self.matrices)
        ):
            raise ValueError("component count does not match m")
        if not isinstance(self.n, int) or isinstance(self.n, bool) or self.n < 0:
            raise ValueError("n must be a nonnegative integer")
        if self.m < 1:
            raise ValueError("at least one quadratic component is required")
        for component in self.matrices:
            if len(component) != self.n:
                raise ValueError("component matrix has wrong row count")
            for i, row in enumerate(component):
                if len(row) != self.n:
                    raise ValueError("component matrix is not square")
                for j, coefficient in enumerate(row):
                    add(coefficient, 0)
                    if j < i and coefficient != 0:
                        raise ValueError("component matrix must be upper triangular")

    def evaluate(self, vector: Sequence[int]) -> Vector:
        if len(vector) != self.n:
            raise ValueError("input vector has wrong dimension")
        result: Vector = []
        for matrix in self.matrices:
            value = 0
            for i in range(self.n):
                value = add(value, multiply(matrix[i][i], multiply(vector[i], vector[i])))
                for j in range(i + 1, self.n):
                    term = multiply(matrix[i][j], multiply(vector[i], vector[j]))
                    value = add(value, term)
            result.append(value)
        return result

    def polar(self, left: Sequence[int], right: Sequence[int]) -> Vector:
        summed = [add(a, b) for a, b in zip(left, right)]
        direct = self.evaluate(summed)
        left_value = self.evaluate(left)
        right_value = self.evaluate(right)
        return [
            add(add(direct[index], left_value[index]), right_value[index])
            for index in range(self.m)
        ]


def quadratic_matrix(
    n: int,
    rows: list[list[list[int]]],
) -> tuple[tuple[tuple[int, ...], ...], ...]:
    """Create a validated tuple of upper-triangular GF(16) matrices."""
    if not isinstance(n, int) or isinstance(n, bool) or n < 0:
        raise ValueError("n must be a nonnegative integer")
    if len(rows) == 0:
        raise ValueError("at least one quadratic component is required")
    result: list[tuple[tuple[int, ...], ...]] = []
    for component in rows:
        if len(component) != n:
            raise ValueError("component matrix has wrong row count")
        matrix_rows: list[tuple[int, ...]] = []
        for i, row in enumerate(component):
            if len(row) != n:
                raise ValueError("component matrix is not square")
            for j, coefficient in enumerate(row):
                add(coefficient, 0)
                if j < i and coefficient != 0:
                    raise ValueError("component matrix must be upper triangular")
            matrix_rows.append(tuple(row))
        result.append(tuple(matrix_rows))
    return tuple(result)


def upper_from_symmetric(left: Matrix, right: Matrix) -> Matrix:
    """Create upper-triangular representation of a characteristic-two matrix."""
    if (
        len(left) != len(right)
        or any(len(row) != len(left) for row in left)
        or any(len(row) != len(left) for row in right)
    ):
        raise ValueError("matrices have incompatible dimensions")
    size = len(left)
    result = [[0 for _ in range(size)] for _ in range(size)]
    for i in range(size):
        for j in range(i, size):
            value = left[i][j]
            if i != j:
                value = add(value, left[j][i])
            else:
                value = left[i][j]
            if right:
                value = add(value, right[i][j])
            result[i][j] = value
    return result

