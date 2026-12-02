# Mathematical Design and Open Decisions

## Core mathematical model

The educational parameters are `q=16`, `v=8`, `o=4`, `n=v+o=12`, and `m=6`.
The secret oil subspace is

```text
O = { (O*x, x) : x in GF(16)^4 } subset GF(16)^12,
```

with `O` an `8 x 4` matrix. Each of the six public quadratic components uses
three coefficient blocks:

```text
P_a(v,o) =
  sum(i<=j) P1[a,i,j] v_i v_j
  + sum(i,j) P2[a,i,j] v_i o_j
  + sum(i<=j) P3[a,i,j] o_i o_j.
```

The dimensions are `P1: 8 x 8` upper triangular, `P2: 8 x 4`, and `P3: 4 x 4`
upper triangular. `P3` is derived so `P_a(O*x,x)=0` as a polynomial identity
for every component `a`. In characteristic two, the diagonal oil coefficient
is

```text
P3[a,i,i] =
  sum(r<=s) P1[a,r,s] O[r,i] O[s,i]
  + sum(r) P2[a,r,i] O[r,i],
```

and for `i<j`:

```text
P3[a,i,j] =
  sum(r<=s) P1[a,r,s] (O[r,i]O[s,j] + O[r,j]O[s,i])
  + sum(r) (P2[a,r,j]O[r,i] + P2[a,r,i]O[r,j]).
```

Adding these coefficients cancels each corresponding vinegar/mixed
coefficient. The public block representation and secret oil-subspace matrix
are stored directly; there is no generic coordinate transform `T` or separate
secret quadratic map in this foundation. This is an educational trapdoor
representation, not an official MAYO key-generation procedure.

## Polar form

For the homogeneous quadratic map `P`, the polar form is

```text
P'(x,y) = P(x+y) - P(x) - P(y).
```

Subtraction equals addition in characteristic two. For upper-triangle
coefficients, diagonal-square terms vanish in the polar form, while each
off-diagonal coefficient `c_ij` contributes
`c_ij(x_i y_j + x_j y_i)`. The resulting map is symmetric and bilinear.

## Educational whipping schedules

For `k` vectors, the diagonal and cross-polar terms number
`r=k(k+1)/2`. The equation-wise coefficients form a matrix
`E in GF(16)^(m x r)`:

```text
P*(s_0,...,s_(k-1)) =
  sum_i E[:,(i,i)] P(s_i)
  + sum_(i<j) E[:,(i,j)] P'(s_i,s_j).
```

Columns are ordered as diagonal pairs `(0,0), (1,1), ...` followed by cross
pairs in lexicographic order. The foundation uses the educational Cauchy
construction

```text
C[a,b] = inverse(a + (6+b)) in GF(16),  a=0,...,5,
```

where field addition is XOR and `b=0,...,r-1`. The row labels `0,...,5` and
column-label values `6,...,6+r-1` are disjoint field elements, so denominators
are nonzero. A Cauchy matrix is superregular: all square minors are nonzero.
For `k=2`, the schedule is the first three columns of the `6 x 6` Cauchy
matrix; for `k=3`, it is the full `6 x 6` matrix. The exact values and
exhaustive minor checks are recorded in [FOUNDATION_AUDIT.md](FOUNDATION_AUDIT.md).

These are mathematically justified educational MDS coefficients, not constants
from the official MAYO specification or a complete MAYO parameter set.
For `k=4`, `r=10>m=6`. A `6 x 10` matrix cannot have full column rank, but
it can have full row rank and be superregular. The implementation now uses
the exact extended Cauchy schedule and a `6 x 16` signing system. This is an
educational construction, not an official MAYO schedule or parameter set.

## Educational signing and verification construction

The educational mode authenticates the relation

```text
F(S; d, salt) = W_E(S) + L(S; d, salt) = t(d, salt)
```

in `GF(16)^6`. Here `W_E` is the Cauchy-whipped map above, `d` is a
32-byte SHAKE-256 message digest, and `salt` is 16 independently random bytes.
Addition is used for subtraction because the field has characteristic two.

The transcript is fully domain-separated:

```text
d = SHAKE256("EDU-MAYO/message/v1" || len(message)_64be || message, 32 bytes)
z = SHAKE256("EDU-MAYO/challenge/v1" || k_byte || d || salt,
             6 + k*6*12 GF(16) elements)
```

`z` is read low nibble first. Its first six elements are target `t`; the next
`k*6*12` elements define `k` matrices `Lambda_i` of shape `6 x 12`, in
`i`, equation-row, input-coordinate order. Define

```text
L(S; d,salt) = sum(i=0..k-1) Lambda_i(d,salt) * s_i.
```

Each component of `S` is a public-coordinate vector in `GF(16)^12`. The exact
same challenge derivation, equation evaluation, and encoding are used by both
signing and verification.

For signing, choose `k` vinegar vectors `v_i in GF(16)^8` and unknown
`x_i in GF(16)^4`, and set

```text
s_i = (v_i + O*x_i, x_i).
```

Let `S0=((v_0,0),...,(v_(k-1),0))`. Each oil variable `x_(i,j)` contributes
the direction vector `(O[:,j], e_j)` to signature component `i`. Since
`P` vanishes on the oil subspace, its polar form also vanishes between any two
oil-subspace directions. Consequently `F(S0 + directions*x)` is affine in
the `4k` oil variables. Construct

```text
b = F(S0)
A[:,q] = F(S0 + direction_q) + b
A*x = t + b.
```

Thus `A` has six rows and `4k` columns: `6 x 8` for `k=2`, `6 x 12` for
`k=3`. On `INCONSISTENT`, signing samples fresh vinegars and retries, up to a
bounded attempt limit. `UNIQUE` and `UNDERDETERMINED` are both successful;
the existing solver sets free variables to zero and the returned vector is
checked by re-evaluating the exact equation before encoding.

The signature wire format is educational and canonical: a fixed `EDUS` magic,
version byte, `k` byte, low-nibble-first encoding of the `12k` public
coordinates, and the 16-byte salt. `k=2`, `k=3`, and `k=4` are supported.
For `k=4`, the payload contains 48 nibbles and is 24 bytes, so the encoded
signature is 46 bytes.

### Deliberate departures from MAYO Round 3

The official Round 3 construction uses a quotient-polynomial ring for its
whipping schedule and parameter-specific polynomial `f`; it derives the
message digest, salt, target, and lambda seed using the official transcripts,
expands lambda from an AES-128-based stream, derives vinegar/random-solution
values from a secret-key-bound SHAKE stream with a counter, and uses the
official compact key and signature formats. The implementation is visible in
the [official specification](https://pqmayo.org/assets/specs/mayo-round3.pdf)
and [MAYO-C `mayo.c`](https://github.com/PQCMayo/MAYO-C/blob/main/src/mayo.c).

This toy replaces those details with a direct field-vector Cauchy coefficient
matrix, SHAKE-derived public linear maps, fresh OS-random salt/vinegars, and a
small versioned custom signature. It retains the diagonal/polar coupled
equation and linear oil solve but is not interoperable with MAYO, not a
parameter adaptation of its standardized sets, and not claimed secure.

## Linear systems and dimensions

For each evaluation, the secret-side point has the form
`s_i=(v_i+O*x_i,x_i)`. After fixing the vinegar vectors, the intended signing
equation has `m=6` rows and `k*o` oil unknowns:

| k | Oil unknowns | Equations | Solver classification when consistent |
|---|---:|---:|---|
| 2 | 8 | 6 | Underdetermined if coefficient rank is 6 |
| 3 | 12 | 6 | Underdetermined if coefficient rank is 6 |
| 4 | 16 | 6 | Underdetermined if coefficient rank is 6 |

An underdetermined consistent system is a valid algebraic solution. The solver
sets free variables to zero and reports `UNDERDETERMINED`; the signer accepts
that solution. An inconsistent system reports the coefficient rank and
augmented rank separately, and the signer retries with fresh vinegars.

## Public verification

Verification decodes the signature, recomputes `d`, `t`, and every `Lambda_i`,
evaluates all diagonal and cross-polar terms with the same `E`, and accepts iff
`W_E(S)+L(S;d,salt)==t`. It uses no secret key or signing-side vinegar data.

## Remaining design decisions

1. The toy transcript intentionally does not match the official MAYO transcript.
2. Do not treat the toy Cauchy matrices as the specification's coefficients.
3. Treat `k=4` as a custom educational Cauchy-whipped extension, not as an
   official MAYO mode or a cryptographically established parameter set.
4. The custom signature encoding is not an official MAYO format.

## Security warning

GF(16), `v=8`, `o=4`, and `m=6` are deliberately small educational parameters.
No part of this project is intended for real authentication, confidentiality,
financial systems, or production cryptography.
