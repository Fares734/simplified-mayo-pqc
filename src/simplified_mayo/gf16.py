"""Arithmetic for the finite field GF(16).

Field elements are represented as integers 0 through 15.  The polynomial basis
uses x**4 + x + 1, corresponding to modulus 0x13.
"""

from __future__ import annotations

MODULUS = 0x13


def add(a: int, b: int) -> int:
    """Add two field elements in characteristic two."""
    _validate(a)
    _validate(b)
    return a ^ b


def multiply(a: int, b: int) -> int:
    """Multiply two field elements by polynomial multiplication modulo x^4+x+1."""
    _validate(a)
    _validate(b)
    result = 0
    while b:
        if b & 1:
            result ^= a
        b >>= 1
        a <<= 1
        if a & 0x10:
            a ^= MODULUS
    return result


def power(a: int, exponent: int) -> int:
    """Raise a field element to an integer exponent."""
    if exponent < 0:
        a = inverse(a)
        exponent = -exponent
    result = 1
    while exponent:
        if exponent & 1:
            result = multiply(result, a)
        a = multiply(a, a)
        exponent >>= 1
    return result


def inverse(a: int) -> int:
    """Return the multiplicative inverse of a nonzero field element."""
    _validate(a)
    if a == 0:
        raise ZeroDivisionError("zero has no multiplicative inverse")
    for candidate in range(1, 16):
        if multiply(a, candidate) == 1:
            return candidate
    raise ArithmeticError("field element has no inverse")


def subtract(a: int, b: int) -> int:
    """Subtract in characteristic two."""
    return add(a, b)


def divide(a: int, b: int) -> int:
    """Divide one field element by a nonzero field element."""
    return multiply(a, inverse(b))


def pack_nibbles(elements: list[int] | tuple[int, ...]) -> bytes:
    """Pack two 4-bit elements per byte, low nibble followed by high nibble."""
    for element in elements:
        _validate(element)
    output = bytearray()
    for index in range(0, len(elements), 2):
        low = elements[index]
        high = elements[index + 1] if index + 1 < len(elements) else 0
        output.append(low | (high << 4))
    return bytes(output)


def unpack_nibbles(data: bytes, count: int) -> list[int]:
    """Decode exactly `count` field elements from nibble-packed bytes."""
    if count < 0:
        raise ValueError("count must be nonnegative")
    if len(data) != (count + 1) // 2:
        raise ValueError("incorrect packed-nibble length")
    if count % 2 and data and data[-1] & 0xF0:
        raise ValueError("unused padding nibble must be zero")
    result: list[int] = []
    for byte in data:
        result.append(byte & 0x0F)
        if len(result) < count:
            result.append(byte >> 4)
    return result


def _validate(element: int) -> None:
    if not isinstance(element, int) or isinstance(element, bool):
        raise TypeError("GF(16) elements must be integers")
    if not 0 <= element < 16:
        raise ValueError("GF(16) elements must be in range(16)")


ADDITION_TABLE = tuple(
    tuple(add(a, b) for b in range(16)) for a in range(16)
)
MULTIPLICATION_TABLE = tuple(
    tuple(multiply(a, b) for b in range(16)) for a in range(16)
)
INVERSE_TABLE = tuple(0 if a == 0 else inverse(a) for a in range(16))
