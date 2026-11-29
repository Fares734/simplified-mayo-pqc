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
    if not 1 <= columns <= M:
        raise ValueError("MDS schedule column count must be between 1 and 6")
    return tuple(
        tuple(inverse(add(row, M + column)) for column in range(columns))
        for row in range(M)
    )


def whipping_schedule(k: int) -> WhippingSchedule:
    """Return an educational MDS schedule, not official MAYO coefficients.

    The k=2 and k=3 matrices use C[i,j] = 1/(i + (6+j)) in GF(16).
    k=4 has no whipping matrix because it would require 10 columns but only
    six equation rows. Its metadata is explicitly labeled UOV-derived.
    """
    if k not in (2, 3, 4):
        raise ValueError("k must be 2, 3, or 4")
    column_count = k * (k + 1) // 2
    if column_count <= M:
        return WhippingSchedule(
            k=k,
            m=M,
            mode="mayo-style-educational",
            terms=_terms(k),
            coefficients=_cauchy_matrix(column_count),
        )
    return WhippingSchedule(
        k=k,
        m=M,
        mode="educational-uov",
        terms=(),
        coefficients=None,
    )
