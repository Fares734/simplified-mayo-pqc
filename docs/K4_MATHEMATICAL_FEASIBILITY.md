# k=4 Mathematical Feasibility

## Scope and conclusion

This document independently examines the `k=4` extension under the project's
existing educational construction. The conclusion is:

- `k=4` has `r=k(k+1)/2=10` whipping terms.
- The whipping schedule is a `6 x 10` Cauchy matrix over GF(16).
- The matrix is superregular: every square submatrix from sizes 1 through 6
  has a nonzero determinant.
- The signing system is `6 x 16`, because `k*o=4*4=16` oil unknowns.
- The extra columns make the linear system underdetermined for full-row-rank
  coefficient matrices.
- The existing Gaussian-elimination solver can correctly represent this
  system and set free variables to zero.
- The complete construction is now implemented as a separately named
  educational mode, not as official MAYO.

Superregularity of the whipping matrix does **not** prove full cryptographic
security or that every `k=4` public map produces a consistently full-row-rank
signing matrix. It is a matrix-property justification plus a successful
integration implementation, not a cryptographic proof.

## Term derivation

For `k` vectors, the whipping terms are:

```text
r = k diagonal terms + k(k-1)/2 cross terms
  = k(k+1)/2
```

| k | Diagonal terms | Cross terms | Total r | Oil unknowns 4k |
|---:|---:|---:|---:|---:|
| 2 | 2 | 1 | 3 | 8 |
| 3 | 3 | 3 | 6 | 12 |
| 4 | 4 | 6 | 10 | 16 |

Term order is:

```text
(0,0),(1,1),(2,2),(3,3),
(0,1),(0,2),(0,3),(1,2),(1,3),(2,3).
```

## Exact k=4 Cauchy matrix

The educational schedule is:

```text
C[a,b] = inverse(a + (6+b)), a=0,...,5, b=0,...,9
```

with GF(16) addition as XOR. Its exact field elements are:

```text
(7,  6, 15,  2, 12,  5, 10,  4,  3,  8)
(6,  7,  2, 15,  5, 12,  4, 10,  8,  3)
(13, 11, 12,  5, 15,  2,  3,  8, 10,  4)
(11, 13,  5, 12,  2, 15,  8,  3,  4, 10)
(9, 14, 10,  4,  3,  8, 15,  2, 12,  5)
(14, 9,  4, 10,  8,  3,  2, 15,  5, 12)
```

These coefficients are an educational extension. They are not values from
official MAYO parameter sets.

## Rank, full column rank, full row rank, and superregularity

For a `6 x 10` matrix:

- **Full row rank** means rank 6. It is possible here because at least six
  columns exist.
- **Full column rank** would mean rank 10. It is impossible for a `6 x 10`
  matrix because rank cannot exceed six.
- **Superregularity** means every square minor of every size is nonzero. Here
  only square submatrices extracted from the `6 x 10` matrix are tested.
- The current `k=4` signing system is a separate `6 x 16` coefficient matrix.
  It needs only enough algebraic structure to have a consistent solution,
  preferably full row rank 6 for every target.

The `6 x 10` schedule may contain a nonzero `6 x 6` minor and is superregular.
This property is weaker and separate from the signer's `6 x 16` oil coefficient
matrix. It is why the old claim that a `6 x 10` matrix simply “cannot work”
was too broad.

## Independent minor validation

The independent Pylance runtime check enumerated all square submatrices and
used GF(16) polynomial multiplication and permutation determinants.

```text
size 1: 60 minors
size 2: 675 minors
size 3: 2400 minors
size 4: 3150 minors
size 5: 1512 minors
size 6: 210 minors
total: 8007
zero determinants: 0
```

The implementation test also independently computes every square minor for
the schedule and requires all 8007 determinants to be nonzero.

## Complete k=4 signing equation

For each public vector:

```text
s_i = (v_i + O*x_i, x_i), i=0,...,3
```

After fixing four vinegar vectors, the system has 16 oil unknowns:

```text
A*x = t+b
A in GF(16)^(6 x 16)
```

The public oil-subspace identity and characteristic-two polar cancellation
remove quadratic oil-only terms. The resulting relation is affine in the 16
oil variables. The challenge-derived linear maps remain linear.

The existing solver:

- computes coefficient rank and augmented rank separately;
- classifies full-row-rank consistent systems as underdetermined;
- sets free variables to zero;
- re-evaluates the complete public relation before encoding.

This correctly represents the `6 x 16` signing dimension.

## Scratch feasibility result

A read-only scratch run generated 30 seeded educational keypairs and challenge
transcripts, constructed the actual affine `6 x 16` matrix with the extended
Cauchy schedule, solved it, and re-evaluated all signatures.

```text
statuses: underdetermined = 30
coefficient/augmented rank pairs: (6,6) = 30
complete relation re-evaluations: 30/30
```

This is evidence of local feasibility for the educational construction, not an
exhaustive algebraic or cryptographic proof. It is also not evidence that the
construction is an official MAYO parameter set.

## Assumptions and unresolved questions

- The Cauchy schedule is a valid educational MDS/superregular schedule.
- Success depends on the affine signing matrix having full row rank 6 and
  the target lying in its column span.
- An underdetermined consistent system is algebraically valid and does not
  require 16 independent equations.
- The solver retries only inconsistent systems; it may encounter degenerate
  signing matrices in which the target is inconsistent.
- No formal proof establishes success probability or security.
- No claim is made about official MAYO Round 3, parameter sets, or cryptographic
  strength.

## Final implementation choice

**Option A — implement `k=4` in the current educational construction.** This
was selected for its documented Cauchy schedule, 8007-nonzero-minor validation,
underlying `6 x 16` affine system, and successful sign/verify/rejection tests.
The implementation remains custom, explicitly educational, and is not
interoperable with official MAYO.
