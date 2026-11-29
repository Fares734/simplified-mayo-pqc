"""Matrices, vectors, and Gaussian elimination over GF(16)."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Sequence

from .gf16 import add, divide, multiply


Vector = list[int]
Matrix = list[list[int]]


class SolveStatus(str, Enum):
    UNIQUE = "unique"
    UNDERDETERMINED = "underdetermined"
    INCONSISTENT = "inconsistent"


@dataclass(frozen=True)
class LinearSolveResult:
    status: SolveStatus
    solution: tuple[int, ...] | None
    rank: int
    rank_augmented: int


def mat_identity(size: int) -> Matrix:
    if not isinstance(size, int) or isinstance(size, bool) or size < 0:
        raise ValueError("matrix size must be a nonnegative integer")
    return [
        [1 if row == column else 0 for column in range(size)]
        for row in range(size)
    ]


def _matrix_width(matrix: Matrix) -> int:
    if not matrix:
        return 0
    width = len(matrix[0])
    for row in matrix:
        if len(row) != width:
            raise ValueError("matrix is not rectangular")
        for value in row:
            add(value, 0)
    return width


def mat_multiply(left: Matrix, right: Matrix) -> Matrix:
    left_width = _matrix_width(left)
    right_width = _matrix_width(right)
    if left_width != len(right):
        raise ValueError("matrix dimensions are incompatible")
    if not left:
        return []

    result = [[0 for _ in range(right_width)] for _ in range(len(left))]
    for i, row in enumerate(left):
        for j in range(right_width):
            value = 0
            for k, left_value in enumerate(row):
                value = add(value, multiply(left_value, right[k][j]))
            result[i][j] = value
    return result


def mat_transpose(matrix: Matrix) -> Matrix:
    _matrix_width(matrix)
    if not matrix:
        return []
    return [list(column) for column in zip(*matrix)]


def mat_vector_multiply(matrix: Matrix, vector: Sequence[int]) -> Vector:
    width = _matrix_width(matrix)
    if len(vector) != width:
        raise ValueError("matrix and vector dimensions are incompatible")
    for value in vector:
        add(value, 0)
    result: Vector = []
    for row in matrix:
        value = 0
        for coefficient, element in zip(row, vector):
            value = add(value, multiply(coefficient, element))
        result.append(value)
    return result


def mat_invert(matrix: Matrix) -> Matrix:
    size = len(matrix)
    if size == 0 or any(len(row) != size for row in matrix):
        raise ValueError("matrix must be nonempty and square")
    identity = mat_identity(size)
    augmented = [
        list(matrix[row]) + identity[row]
        for row in range(size)
    ]
    rank = rref(augmented)
    if rank != size:
        raise ValueError("matrix is not invertible")
    return [row[size:] for row in augmented]


def rref(matrix: Matrix) -> int:
    """Reduce a matrix in place and return its rank."""
    if not matrix:
        return 0
    width = _matrix_width(matrix)

    pivot_row = 0
    for column in range(width):
        pivot = next(
            (row for row in range(pivot_row, len(matrix))
             if matrix[row][column] != 0),
            None,
        )
        if pivot is None:
            continue
        matrix[pivot_row], matrix[pivot] = matrix[pivot], matrix[pivot_row]
        pivot_value = matrix[pivot_row][column]
        matrix[pivot_row] = [
            divide(value, pivot_value) for value in matrix[pivot_row]
        ]
        for row in range(len(matrix)):
            if row == pivot_row or matrix[row][column] == 0:
                continue
            factor = matrix[row][column]
            matrix[row] = [
                add(value, multiply(factor, pivot_row_value))
                for value, pivot_row_value in zip(
                    matrix[row], matrix[pivot_row]
                )
            ]
        pivot_row += 1
        if pivot_row == len(matrix):
            break
    return pivot_row


def matrix_rank(matrix: Matrix) -> int:
    """Return the rank without modifying the input matrix."""
    return rref([list(row) for row in matrix])


def solve_linear_system(matrix: Matrix, target: Sequence[int]) -> LinearSolveResult:
    """Solve a GF(16) system with explicit status classification."""
    if len(target) != len(matrix):
        raise ValueError("target length does not match matrix row count")
    width = _matrix_width(matrix)
    for value in target:
        add(value, 0)

    augmented = [list(row) + [target[index]] for index, row in enumerate(matrix)]
    coefficient_rank = matrix_rank(matrix)
    augmented_rank = rref(augmented)
    for row in augmented:
        if all(value == 0 for value in row[:-1]) and row[-1] != 0:
            return LinearSolveResult(
                SolveStatus.INCONSISTENT,
                None,
                coefficient_rank,
                augmented_rank,
            )

    solution = [0] * width
    pivot_columns: list[int] = []
    for row in range(augmented_rank):
        pivot = next(
            (column for column in range(width) if augmented[row][column] != 0),
            None,
        )
        if pivot is not None:
            pivot_columns.append(pivot)
            solution[pivot] = augmented[row][-1]
    if len(pivot_columns) == width:
        return LinearSolveResult(
            SolveStatus.UNIQUE,
            tuple(solution),
            coefficient_rank,
            augmented_rank,
        )
    return LinearSolveResult(
        SolveStatus.UNDERDETERMINED,
        tuple(solution),
        coefficient_rank,
        augmented_rank,
    )


def add_vectors(left: Sequence[int], right: Sequence[int]) -> Vector:
    if len(left) != len(right):
        raise ValueError("vector lengths differ")
    return [add(a, b) for a, b in zip(left, right)]
