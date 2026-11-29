import pytest

from simplified_mayo.gf16 import add, multiply
from simplified_mayo.quadratic import QuadraticMap, quadratic_matrix


def sample_map() -> QuadraticMap:
    matrices = quadratic_matrix(
        3,
        [
            [[1, 2, 3], [0, 4, 5], [0, 0, 6]],
            [[2, 0, 7], [0, 3, 8], [0, 0, 9]],
        ],
    )
    return QuadraticMap(2, 3, matrices)


def test_direct_evaluation_matches_independent_expanded_loop() -> None:
    quadratic = sample_map()
    vector = [2, 3, 4]
    actual = quadratic.evaluate(vector)
    expected: list[int] = []
    for matrix in quadratic.matrices:
        value = 0
        for i in range(3):
            value = add(value, multiply(matrix[i][i], multiply(vector[i], vector[i])))
            for j in range(i + 1, 3):
                value = add(
                    value,
                    multiply(matrix[i][j], multiply(vector[i], vector[j]))
                )
        expected.append(value)
    assert actual == expected


def test_polar_form_matches_definition() -> None:
    quadratic = sample_map()
    left = [1, 2, 3]
    right = [4, 5, 6]
    summed = [add(a, b) for a, b in zip(left, right)]
    expected = [
        add(add(direct, left_value), right_value)
        for direct, left_value, right_value in zip(
            quadratic.evaluate(summed),
            quadratic.evaluate(left),
            quadratic.evaluate(right),
        )
    ]
    assert quadratic.polar(left, right) == expected


def test_polar_form_is_symmetric() -> None:
    quadratic = sample_map()
    left = [3, 7, 11]
    right = [2, 5, 13]
    assert quadratic.polar(left, right) == quadratic.polar(right, left)


def test_polar_form_matches_cross_term_expansion_independently() -> None:
    quadratic = sample_map()
    left = [3, 7, 11]
    right = [2, 5, 13]
    expected: list[int] = []
    for matrix in quadratic.matrices:
        value = 0
        for i in range(quadratic.n):
            for j in range(i + 1, quadratic.n):
                value = add(value, multiply(matrix[i][j], multiply(left[i], right[j])))
                value = add(value, multiply(matrix[i][j], multiply(left[j], right[i])))
        expected.append(value)
    assert quadratic.polar(left, right) == expected


def test_polar_form_is_bilinear() -> None:
    quadratic = sample_map()
    left = [1, 4, 8]
    other = [2, 3, 5]
    right = [7, 9, 12]
    summed = [add(a, b) for a, b in zip(left, other)]
    expected = [
        add(a, b)
        for a, b in zip(quadratic.polar(left, right), quadratic.polar(other, right))
    ]
    assert quadratic.polar(summed, right) == expected


def test_quadratic_map_rejects_invalid_direct_construction() -> None:
    with pytest.raises(ValueError):
        QuadraticMap(2, 3, ())
    with pytest.raises(ValueError):
        quadratic_matrix(2, [[[1, 0], [1, 1]]])
