import pytest

from simplified_mayo.gf16 import (
    ADDITION_TABLE,
    INVERSE_TABLE,
    MULTIPLICATION_TABLE,
    add,
    divide,
    inverse,
    multiply,
    pack_nibbles,
    power,
    unpack_nibbles,
)


def _polynomial_product_mod(a: int, b: int) -> int:
    product = 0
    for bit in range(4):
        if (b >> bit) & 1:
            product ^= a << bit
    for degree in range(7, 3, -1):
        if (product >> degree) & 1:
            product ^= 0x13 << (degree - 4)
    return product


def _polynomial_remainder(dividend: int, divisor: int) -> int:
    divisor_degree = divisor.bit_length() - 1
    for degree in range(dividend.bit_length() - 1, divisor_degree - 1, -1):
        if (dividend >> degree) & 1:
            dividend ^= divisor << (degree - divisor_degree)
    return dividend


def test_tables_match_polynomial_reference() -> None:
    for a in range(16):
        for b in range(16):
            assert ADDITION_TABLE[a][b] == (a ^ b)
            assert MULTIPLICATION_TABLE[a][b] == _polynomial_product_mod(a, b)


def test_reduction_polynomial_is_irreducible_over_gf2() -> None:
    polynomial = 0x13
    assert polynomial & 1
    assert (polynomial >> 1) & 1
    assert (polynomial >> 2) & 1 == 0
    assert (polynomial >> 3) & 1 == 0
    assert (polynomial >> 4) & 1
    # A quartic with no linear factor is irreducible unless divisible by x^2+x+1.
    for value in (0, 1):
        evaluation = (value**4) ^ value ^ 1
        assert evaluation != 0
    assert _polynomial_remainder(polynomial, 0x7) != 0


def test_addition_is_xor() -> None:
    for a in range(16):
        for b in range(16):
            assert add(a, b) == (a ^ b)
            assert 0 <= add(a, b) < 16


def test_addition_identity_inverse_and_associativity() -> None:
    for a in range(16):
        assert add(a, 0) == a
        assert add(a, a) == 0
        for b in range(16):
            assert add(a, b) == add(b, a)
            for c in range(16):
                assert add(add(a, b), c) == add(a, add(b, c))


def test_multiplication_table_properties() -> None:
    for a in range(16):
        assert MULTIPLICATION_TABLE[a][0] == 0
        assert MULTIPLICATION_TABLE[a][1] == a
        for b in range(16):
            assert MULTIPLICATION_TABLE[a][b] == multiply(a, b)
            assert multiply(a, b) == multiply(b, a)
            for c in range(16):
                assert multiply(multiply(a, b), c) == multiply(a, multiply(b, c))
                assert multiply(a, add(b, c)) == add(
                    multiply(a, b), multiply(a, c)
                )


def test_every_nonzero_element_has_inverse() -> None:
    for a in range(1, 16):
        inverse_value = inverse(a)
        assert INVERSE_TABLE[a] == inverse_value
        assert multiply(a, inverse_value) == 1
        assert divide(12, a) == multiply(12, inverse_value)


def test_zero_inverse_is_rejected() -> None:
    with pytest.raises(ZeroDivisionError):
        inverse(0)
    with pytest.raises(ZeroDivisionError):
        divide(1, 0)


def test_power_and_field_range_checks() -> None:
    assert power(2, 0) == 1
    assert power(2, 1) == 2
    for a in range(1, 16):
        assert power(a, 15) == 1
    with pytest.raises(ValueError):
        multiply(16, 1)
    with pytest.raises(ValueError):
        add(-1, 1)


def test_nibble_packing_round_trip() -> None:
    values = [0, 1, 2, 15, 10, 5, 7]
    packed = pack_nibbles(values)
    assert unpack_nibbles(packed, len(values)) == values
    assert len(packed) == (len(values) + 1) // 2


def test_nibble_packing_rejects_malformed_data() -> None:
    with pytest.raises(ValueError):
        pack_nibbles([16])
    with pytest.raises(ValueError):
        unpack_nibbles(b"\x00", 3)
    with pytest.raises(ValueError):
        unpack_nibbles(b"\x10", 1)
