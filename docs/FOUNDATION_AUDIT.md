# Foundation Audit: Milestones 1-5

## Scope and result

This audit covers GF(16), finite-field linear algebra, homogeneous quadratic
maps and polar forms, the oil-subspace key representation, whipping schedule
dimensions, and deterministic test randomness. Signing and verification
follow-ups are recorded separately in the signing, verification, and final
QA documents.

The complete test suite passes: **40 passed**. The audited schedules for
`k=2,3` are educational MDS constructions; they are not official MAYO
coefficient sets and do not make this project an implementation of the MAYO
specification.

## GF(16)

### Representation and checks

Elements are nibbles `0..15` in the polynomial basis, reduced modulo

```text
x^4 + x + 1  (binary 0b10011, hexadecimal 0x13).
```

Addition and subtraction are XOR. Multiplication is polynomial multiplication
followed by reduction modulo `0x13`. The reduction polynomial is irreducible
over GF(2): it has no roots in GF(2) and is not divisible by the only
irreducible quadratic over GF(2), `x^2+x+1`.

The generated inverse table is:

```text
(0, 1, 9, 14, 13, 11, 7, 6, 15, 2, 12, 5, 10, 4, 3, 8)
```

Zero's table entry is a sentinel; calling `inverse(0)` raises
`ZeroDivisionError`. Tests check all `15` nonzero inverses, all table entries
against independent polynomial multiplication, the field identities,
commutativity, associativity, distributivity, and `a^15=1` for every nonzero
element.

Nibble serialization is low-nibble first. Odd-length payloads use a zero high
nibble in the last byte. The audit found the decoder accepted nonzero unused
padding, creating noncanonical encodings; it now rejects such bytes.

## Linear algebra

The audit found a rank-reporting defect in `solve_linear_system`: it previously
used the augmented rank as the coefficient rank and then incremented the
augmented rank again for inconsistent systems. The solver now computes
coefficient and augmented ranks separately. For example, a rank-1 coefficient
matrix with an inconsistent target reports `(rank, rank_augmented) = (1, 2)`.

The solver returns:

- `UNIQUE` when a consistent system has rank equal to the number of unknowns;
- `UNDERDETERMINED` for a consistent system with free variables, with free
  variables set to zero in the returned representative;
- `INCONSISTENT` with no solution when a zero coefficient row has a nonzero
  augmented entry.

This directly covers the expected `6 x 8` and `6 x 12` future `k=2,3` signing
shapes. Consistent full-row-rank examples are correctly reported as
underdetermined and re-evaluate to the requested target. They are not failures.

Matrix multiplication, vector multiplication, transpose, inversion, RREF, and
rank calculation are tested. Ragged matrices, invalid field values, and
incompatible empty-matrix products are rejected rather than silently truncated.
`matrix_rank` copies its input, so it does not mutate caller-owned data.

## Quadratic maps and polar forms

Each component stores upper-triangle coefficients: diagonal `x_i^2` terms and
off-diagonal `x_i*x_j` terms. The polar form is evaluated as

```text
P'(x,y) = P(x+y) + P(x) + P(y)
        = sum(i<j) c_ij (x_i*y_j + x_j*y_i).
```

Tests compare the polar evaluation with the expanded cross-term equation and
verify symmetry and bilinearity. Directly constructed quadratic maps now also
validate component count, shape, upper-triangle form, and coefficient ranges.

## Secret oil subspace and key generation

The dimensions are:

| Object | Dimensions |
|---|---:|
| Oil-subspace matrix `O` | `8 x 4` |
| `P1` blocks | 6 upper-triangular `8 x 8` matrices |
| `P2` blocks | 6 `8 x 4` matrices |
| `P3` blocks | 6 upper-triangular `4 x 4` matrices |
| Public input / output | `n=12`, `m=6` |

For each component, `P3` is selected so that the polynomial coefficients of
`P(O*x,x)` cancel. In characteristic two, the diagonal coefficient is

```text
P3[i,i] =
  sum(r<=s) P1[r,s] O[r,i] O[s,i]
  + sum(r) P2[r,i] O[r,i],
```

and the off-diagonal coefficient for `i<j` is

```text
P3[i,j] =
  sum(r<=s) P1[r,s] (O[r,i]O[s,j] + O[r,j]O[s,i])
  + sum(r) (P2[r,j]O[r,i] + P2[r,i]O[r,j]).
```

Adding these same coefficients from the `P1/P2` substitution and `P3` yields
zero. The independent test checks every oil diagonal and cross monomial in all
six equations, rather than calling the implementation's derivation helper.
Another test evaluates each equation using a separate expanded-block loop and
compares it with public-map evaluation.

The actual key object stores public blocks in both key records and stores `O`
only in the secret key. This confirms representation consistency, but is not a
proof that the toy public map hides `O`; there is no generic secret coordinate
transform or separate secret map in the current construction.

## Whipping coefficients and MDS validation

For `k` vectors, the number of diagonal plus cross-polar terms is
`r=k(k+1)/2`. With `m=6`, the coefficient matrix has dimensions `6 x r`:

- `k=2`: `r=3`, so the schedule is `6 x 3`;
- `k=3`: `r=6`, so the schedule is `6 x 6`;
- `k=4`: `r=10`, so a `6 x 10` matrix cannot have full column rank. It can
  nevertheless have full row rank and be superregular.

For the first two cases, the implementation derives coefficients from a
Cauchy matrix:

```text
C[a,b] = 1 / (a + (6+b)) in GF(16), a=0,...,5.
```

The two sets of field elements are disjoint, so all denominators are nonzero.
Cauchy matrices are superregular: every square minor is nonzero. The tested
`k=2` matrix uses columns 0-2; the `k=3` matrix uses all six columns:

```text
k=2 (6 x 3):
  7   6  15
  6   7   2
 13  11  12
 11  13   5
  9  14  10
 14   9   4

k=3 (6 x 6):
  7   6  15   2  12   5
  6   7   2  15   5  12
 13  11  12   5  15   2
 11  13   5  12   2  15
  9  14  10   4   3   8
 14   9   4  10   8   3
```

An automated test independently computes determinants by permutation expansion
and checks all square minors: **83 minors** for `k=2`, **923 minors** for
`k=3`, and **8007 minors** for `k=4`, with no zero determinants. The columns
are ordered as diagonal terms first, then cross terms in lexicographic order.

These are valid educational MDS/superregular schedules for their dimensions,
not official MAYO coefficients and not a claim that the remaining MAYO protocol
conditions or parameter-set security requirements are satisfied. `k=4` is
now implemented as a custom Cauchy-whipped educational mode with a `6 x 16`
signing system. See [K4_MATHEMATICAL_FEASIBILITY.md](K4_MATHEMATICAL_FEASIBILITY.md).

## Reproducible tests and secure defaults

Key generation accepts an injected `RandomSource` protocol for deterministic
tests. The deterministic adapter is defined only inside the test suite and is
not imported by application modules. With no source passed, field elements and
bytes still come directly from Python's `secrets` module. Tests confirm
same-seed reproducibility, different-seed divergence, and the secure default
delegation.

The RNG source is checked for in-range integer samples and exact byte lengths.
This injection interface is for tests; it does not make the deterministic
adapter suitable for production.

## Issues corrected

1. Rejected nonzero unused nibble padding on decode.
2. Corrected coefficient/augmented rank reporting for inconsistent systems.
3. Ensured consistent underdetermined `k=2,3,4`-shaped systems return a valid
   free-zero solution instead of being treated as failures.
4. Replaced scalar, unvalidated whipping placeholders with exact educational
   `m x r` Cauchy matrices for `k=2,3,4`.
5. Kept `k=4` explicit: a `6 x 10` superregular schedule is used only with the
   custom educational `6 x 16` affine system.
6. Corrected `evaluate_public_on_oil`, which previously evaluated `(0,x)`
   rather than the secret subspace point `(O*x,x)`.
7. Replaced the ignored generic RNG argument with an explicit optional source;
   the default path remains OS-backed.
8. Added quadratic-map construction validation, rectangular matrix checks, and
   direct independent tests for the key polynomial identity.

## Tests and actual results

The full configured pytest suite was run through the workspace-selected Python
environment after the code changes:

```text
40 passed in 2.19s
```

The suite includes exhaustive finite-field identities/table checks,
independent polynomial arithmetic, all requested solver classifications,
MDS minor checks, independent key-block cancellation, seeded key reproducibility,
and RNG default-path checks.

## Remaining limitations

- Signing and verification remain intentionally unimplemented pending review.
- Hash-to-field, Round 3 salt and linear-term details, serialization, retry
  semantics, and official parameter compatibility are not audited as code.
- The Cauchy matrices validate a mathematical MDS property only; they are not
  MAYO's specification coefficients.
- The toy key representation has no general coordinate transform, and no
  cryptographic security or concealment claim is made.
- The exact Python 3.13.2 runtime was not independently confirmed in this audit.
- `k=4` is not an official MAYO parameter set. It is a custom educational
  Cauchy-whipped extension with no security claim.

## Reference

- Official MAYO Round 3 specification: https://pqmayo.org/assets/specs/mayo-round3.pdf
- MAYO-C reference implementation: https://github.com/PQCMayo/MAYO-C/blob/main/src/mayo.c

## Follow-up: signing/verification milestones

After review of this foundation audit, the educational signer and public
verifier were added in `scheme.py` and `verification.py`. They use the
domain-separated SHAKE transcript, Cauchy-whipped equation, and affine oil
system described in [SIGNING_AND_VERIFICATION.md](SIGNING_AND_VERIFICATION.md).
This follow-up does not change the audit's conclusion: the implementation is
not official MAYO. `k=4` is implemented only as the documented custom
educational mode.

The post-audit end-to-end tests cover `k=2,3,4`, malformed/tampered signatures,
wrong keys, retry handling, and an independent relation evaluator. The current
complete suite result is maintained in [PROGRESS.md](PROGRESS.md).
