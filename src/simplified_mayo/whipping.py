"""Toy whipping schedules for the MAYO-style polar construction."""

from __future__ import annotations

from dataclasses import dataclass

from .gf16 import add, inverse


M = 6
Term = tuple[int, int]


@dataclass(frozen=True)
class WhippingSchedule:
    k: int
    m: int
    mode: str
    terms: tuple[Term, ...]
    coefficients: tuple[tuple[int, ...], ...] | None


def _terms(k: int) -> tuple[Term, ...]:
    diagonal = tuple((index, index) for index in range(k))
    cross = tuple(
        (left, right)
        for left in range(k)
        for right in range(left + 1, k)
    )
    return diagonal + cross


def _cauchy_matrix(columns: int) -> tuple[tuple[int, ...], ...]:
    """Build a 6-by-columns Cauchy matrix over the polynomial-basis GF(16)."""
    if not 1 <= columns <= 10:
        raise ValueError("MDS schedule column count must be between 1 and 10")
    return tuple(
        tuple(inverse(add(row, M + column)) for column in range(columns))
        for row in range(M)
    )


def whipping_schedule(k: int) -> WhippingSchedule:
    """Return an educational MDS schedule, not official MAYO coefficients.

    k=2, k=3, and k=4 use C[i,j] = 1/(i + (6+j)) in GF(16).
    k=4 therefore has a 6 x 10 superregular matrix.  A superregular schedule
    does not by itself prove that the complete signing construction is secure;
    for this project it is an explicitly educational extension with no official
    MAYO parameter-set or security claim.
    """
    if k not in (2, 3, 4):
        raise ValueError("k must be 2, 3, or 4")
    column_count = k * (k + 1) // 2
    return WhippingSchedule(
        k=k,
        m=M,
        mode="mayo-style-educational",
        terms=_terms(k),
        coefficients=_cauchy_matrix(column_count),
    )
