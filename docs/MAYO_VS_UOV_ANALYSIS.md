# MAYO versus UOV: Mathematical Analysis

## Scope

This document compares:

- Approach A: an official MAYO construction;
- Approach B: a faithful toy adaptation of the MAYO mechanism;
- Approach C: a UOV-derived educational construction.

It is based on the official MAYO Round 3 specification and the official
MAYO-C implementation. It deliberately distinguishes `k=2/3` toy shapes from
the invalid `k=4` standard-whipping case.

## Classical UOV

A classical UOV quadratic map has variables divided into vinegar and oil:

`x = (v,o)`.

For each quadratic component, the secret matrix is block-shaped so that terms
containing two oil variables vanish:

```text
F_a = [ F1_a  F2_a ]
      [   0    0   ]
```

After fixing `v`, substitution gives:

`F_a(v,o) = linear_a(v)o + constant_a(v)`.

Thus the signing equation is linear in oil variables:

`A_o o = y`.

Classical UOV is usually a direct public-map inversion problem. It does not
use a separate `k` evaluation emulation step.

## Actual MAYO

MAYO starts with a UOV-style secret oil subspace but constructs a public map
that is not an ordinary UOV public map of full size. The public quadratic map
is used to define a whipped map over `k` vectors:

```text
P*(s0,...,s(k-1)) =
  sum_i Eii P(si)
  + sum_i<j Eij P'(si,sj)
  + L(Lambda,S)
```

where:

- `P'(x,y)=P(x+y)-P(x)-P(y)` is the polar form;
- `Eij` are GF(16) whipping coefficients;
- `Lambda` is a hash-derived linear term used in Round 3;
- `O^k` is the effective signing subspace.

In the current educational implementation, the schedule is a coefficient matrix
`E` of shape `m x k(k+1)/2`, with one column for each diagonal or cross-polar
term. For `k=2,3`, a Cauchy construction over GF(16) provides a superregular
matrix (all square minors nonzero). This proves the toy matrix dimensions can
support an MDS schedule; it does not reproduce the official MAYO coefficients,
protocol, or parameter sets.

The public map vanishes on an oil subspace of dimension `o`, while the signing
domain has effective dimension `k*o`. The `k` evaluations are not independent
maps. They are coupled by the diagonal and cross polar terms.

### Signing

For each component of the oil construction:

1. Hash the message, sample a random salt, and derive the target and linear maps.
2. Sample `k` vinegar vectors.
3. Substitute `si=(vi+Oxi,xi)`.
4. Compute the `m x k*o` linear coefficient matrix `A`.
5. Solve `A*x=y`.
6. Retry with fresh vinegars if the system is inconsistent; accept consistent
   underdetermined systems.
7. Return the packed `k*n` values plus salt.

### Verification

Verification recomputes `t` and `Lambda`, decodes `k` vectors, evaluates all
diagonal and polar terms, applies whipping and the linear term, and accepts iff
the result equals `t`.

## Proposed toy parameters

The assignment parameters are:

- `q=16`;
- `n=12`;
- `o=4`;
- `v=8`;
- `m=6`;
- `k=2,3,4`.

They give:

```text
n = v + o
ko >= m for k=2,3,4
v >= m
```

The standard MAYO whipping condition is:

`k(k+1)/2 <= m`

and the whipping schedule must be MDS. Therefore:

| k | k(k+1)/2 | m | Standard whipping possible |
|---|---:|---:|---|
| 2 | 3 | 6 | Yes |
| 3 | 6 | 6 | Boundary: yes, with a valid MDS schedule |
| 4 | 10 | 6 | Educational mode: superregular schedule + 6 x 16 solve |

For `k=4`, there are 10 pairing labels and only a six-row target. A `6 x 10`
matrix cannot have full column rank, but it can have full row rank and be
superregular. This does not prove an official MAYO parameter set or security;
it only allows the existing educational affine construction to add a
custom Cauchy schedule and a `6 x 16` signing system.

## Three approaches

| Approach | Mathematical basis | Advantages | Limitations | Assignment compatibility |
|---|---|---|---|---|
| A. Official MAYO | NIST parameters and exact specification | Highest fidelity, audited conventions | Cannot simply replace official parameters; official parameter sets are large | Only by a clearly justified parameter adaptation |
| B. Simplified official-style MAYO | One public map, oil subspace, polar terms, whipping, and GF16 Gaussian elimination | Preserves the mechanism; k=2, k=3, and k=4 are toy experiments | k=4 needs an explicitly custom Cauchy extension; no real security claim | Best academically correct interpretation |
| C. UOV-derived educational construction | Independent maps or a public evaluation sum | Simple to implement and explain | It is not MAYO and loses polar whipping | Only as a labeled fallback/comparison |

## Corrected toy construction

The educational implementation uses Approach B's coupled diagonal/polar
structure for `k=2,3,4`, with explicit toy transcripts and coefficients:

1. Generate `P1_a` and `P2_a` over GF(16).
2. Generate the oil subspace matrix `O`.
3. Derive `P3_a`.
4. Keep all public component blocks together.
5. Use `P'(x,y)=P(x+y)-P(x)-P(y)`.
6. Build the diagonal and cross whipping terms.
7. Add the domain-separated SHAKE-derived educational linear term.
8. Solve the resulting `m x k*o` system.
9. Verify with the same whipped expression.

For `k=4`, the ten term columns cannot have full column rank in six rows, but
the matrix can be full-row-rank and superregular. The implementation adds the
extended Cauchy schedule and solves a `6 x 16` affine system. This is a
custom educational mode, not official MAYO `k=4`.

## References

- MAYO official specification: https://pqmayo.org/assets/specs/mayo-round3.pdf
- MAYO project: https://pqmayo.org/
- Official MAYO-C implementation:
  https://github.com/PQCMayo/MAYO-C
- liboqs MAYO metadata:
  https://github.com/open-quantum-safe/liboqs/blob/main/docs/algorithms/sig/mayo.md
