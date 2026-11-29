import pytest

from simplified_mayo.linalg import (
    SolveStatus,
    mat_identity,
    mat_invert,
    mat_multiply,
    matrix_rank,
    mat_transpose,
    mat_vector_multiply,
    rref,
    solve_linear_system,
)


def test_identity_and_matrix_multiply() -> None:
    identity = mat_identity(3)
    matrix = [[1, 2, 3], [4, 5, 6], [7, 8, 9]]
    assert mat_multiply(identity, matrix) == matrix
    assert mat_multiply(matrix, identity) == matrix
    assert mat_multiply([[1, 2], [3, 4]], [[5], [6]]) == [[9], [4]]
    assert mat_multiply([[], []], []) == [[], []]


def test_transpose_and_matrix_vector_multiply() -> None:
    matrix = [[1, 2, 3], [4, 5, 6]]
    assert mat_transpose(matrix) == [[1, 4], [2, 5], [3, 6]]
    assert len(mat_vector_multiply(matrix, [1, 1, 1])) == 2


def test_matrix_inverse() -> None:
    matrix = [[1, 0, 0], [0, 1, 1], [0, 1, 0]]
    inverse = mat_invert(matrix)
    assert mat_multiply(matrix, inverse) == mat_identity(3)
    assert mat_multiply(inverse, matrix) == mat_identity(3)


def test_unique_solution() -> None:
    result = solve_linear_system([[1, 0], [0, 1]], [1, 2])
    assert result.status == SolveStatus.UNIQUE
    assert result.solution == (1, 2)


def test_underdetermined_solution_sets_free_variables_to_zero() -> None:
    matrix = [[1, 0, 1], [0, 1, 1]]
    result = solve_linear_system(matrix, [1, 2])
    assert result.status == SolveStatus.UNDERDETERMINED
    assert result.solution is not None
    assert mat_vector_multiply(matrix, result.solution) == [1, 2]


def test_inconsistent_system() -> None:
    result = solve_linear_system([[1, 1], [0, 0]], [1, 1])
    assert result.status == SolveStatus.INCONSISTENT
    assert result.solution is None
    assert result.rank == 1
    assert result.rank_augmented == 2


def test_rref_rank() -> None:
    matrix = [[1, 1, 0], [0, 0, 1], [1, 1, 1]]
    assert rref(matrix) == 2
    assert matrix == [[1, 1, 0], [0, 0, 1], [0, 0, 0]]


def test_matrix_rank_does_not_modify_input() -> None:
    matrix = [[1, 2, 3], [2, 4, 6]]
    original = [row[:] for row in matrix]
    assert matrix_rank(matrix) == 1
    assert matrix == original


def test_mayo_signing_shapes_are_consistently_underdetermined() -> None:
    for unknowns in (8, 12):
        matrix = [[1 if row == column else 0 for column in range(unknowns)]
                  for row in range(6)]
        target = [1, 2, 3, 4, 5, 6]
        result = solve_linear_system(matrix, target)
        assert result.status == SolveStatus.UNDERDETERMINED
        assert result.rank == result.rank_augmented == 6
        assert result.solution is not None
        assert result.solution[:6] == tuple(target)
        assert result.solution[6:] == (0,) * (unknowns - 6)
        assert mat_vector_multiply(matrix, result.solution) == target


def test_incompatible_empty_matrix_product_is_rejected() -> None:
    with pytest.raises(ValueError):
        mat_multiply([[1]], [])


def test_invalid_dimensions_are_rejected() -> None:
    with pytest.raises(ValueError):
        mat_multiply([[1, 2]], [[1], [2], [3]])
    with pytest.raises(ValueError):
        solve_linear_system([[1, 0]], [1, 2])
    with pytest.raises(ValueError):
        mat_multiply([[1, 2], [3]], [[1], [2]])
    with pytest.raises(ValueError):
        mat_vector_multiply([[1, 2], [3]], [1, 2])
