from itertools import combinations, permutations

from simplified_mayo.gf16 import add, multiply
from simplified_mayo.whipping import whipping_schedule


def _determinant(matrix: list[list[int]]) -> int:
    size = len(matrix)
    result = 0
    for permutation in permutations(range(size)):
        term = 1
        for row, column in enumerate(permutation):
            term = multiply(term, matrix[row][column])
        result = add(result, term)
    return result


def _assert_all_square_minors_nonzero(
    matrix: tuple[tuple[int, ...], ...],
) -> int:
    row_count = len(matrix)
    column_count = len(matrix[0])
    checked = 0
    for size in range(1, min(row_count, column_count) + 1):
        for row_indices in combinations(range(row_count), size):
            for column_indices in combinations(range(column_count), size):
                minor = [
                    [matrix[row][column] for column in column_indices]
                    for row in row_indices
                ]
                assert _determinant(minor) != 0
                checked += 1
    return checked


def test_k2_educational_whipping_matrix_has_mds_minors() -> None:
    schedule = whipping_schedule(2)
    assert schedule.mode == "mayo-style-educational"
    assert schedule.m == 6
    assert schedule.terms == ((0, 0), (1, 1), (0, 1))
    assert schedule.coefficients == (
        (7, 6, 15),
        (6, 7, 2),
        (13, 11, 12),
        (11, 13, 5),
        (9, 14, 10),
        (14, 9, 4),
    )
    assert _assert_all_square_minors_nonzero(schedule.coefficients) == 83


def test_k3_educational_whipping_matrix_has_mds_minors() -> None:
    schedule = whipping_schedule(3)
    assert schedule.mode == "mayo-style-educational"
    assert schedule.m == 6
    assert schedule.terms == (
        (0, 0), (1, 1), (2, 2), (0, 1), (0, 2), (1, 2),
    )
    assert schedule.coefficients == (
        (7, 6, 15, 2, 12, 5),
        (6, 7, 2, 15, 5, 12),
        (13, 11, 12, 5, 15, 2),
        (11, 13, 5, 12, 2, 15),
        (9, 14, 10, 4, 3, 8),
        (14, 9, 4, 10, 8, 3),
    )
    assert _assert_all_square_minors_nonzero(schedule.coefficients) == 923


def test_k4_educational_whipping_matrix_is_superregular() -> None:
    schedule = whipping_schedule(4)
    assert schedule.mode == "mayo-style-educational"
    assert schedule.m == 6
    assert schedule.terms == (
        (0, 0), (1, 1), (2, 2), (3, 3),
        (0, 1), (0, 2), (0, 3), (1, 2), (1, 3), (2, 3),
    )
    assert schedule.coefficients == (
        (7, 6, 15, 2, 12, 5, 10, 4, 3, 8),
        (6, 7, 2, 15, 5, 12, 4, 10, 8, 3),
        (13, 11, 12, 5, 15, 2, 3, 8, 10, 4),
        (11, 13, 5, 12, 2, 15, 8, 3, 4, 10),
        (9, 14, 10, 4, 3, 8, 15, 2, 12, 5),
        (14, 9, 4, 10, 8, 3, 2, 15, 5, 12),
    )
    assert _assert_all_square_minors_nonzero(schedule.coefficients) == 8007


def test_invalid_k_is_rejected() -> None:
    try:
        whipping_schedule(1)
    except ValueError:
        return
    raise AssertionError("invalid k did not raise")
