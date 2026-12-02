# Educational Signing and Verification

## Scope

This document defines the project's toy `k=2,3,4` signing relation. The
implementation is not the official MAYO Round 3 algorithm, does not use a
standard MAYO parameter set, and is not secure for real use. All public map
outputs and target vectors have six GF(16) elements.

## Official Round 3 comparison

The official specification and MAYO-C implementation include:

1. A SHAKE-256 message digest.
2. A randomizer and a salt derived from the digest, randomizer, and secret-key
   seed.
3. A SHAKE stream from digest and salt that yields the target and a lambda seed.
4. An AES-128-based expansion for the lambda values used in the hash-derived
   linear term.
5. A quotient-polynomial ring for the whipping terms, with a parameter-specific
   polynomial and schedule.
6. Counter-derived vinegar vectors and random initial oil solution data.
7. A structured linear solve that samples a solution to the signing system.
8. A signature containing the packed `k*n` field elements and salt.
9. Public verification by recomputing the target/lambda and checking the
   whipped public-map equation.

References:

- [Official MAYO Round 3 specification](https://pqmayo.org/assets/specs/mayo-round3.pdf)
- [MAYO-C implementation, `mayo.c`](https://github.com/PQCMayo/MAYO-C/blob/main/src/mayo.c)
- [MAYO-C arithmetic solver, `arithmetic.c`](https://github.com/PQCMayo/MAYO-C/blob/main/src/arithmetic.c)

The toy implementation retains the high-level diagonal/polar coupling, a
message/salt target, a hash-derived linear term, and the oil-variable linear
solve. It does **not** copy official coefficients, polynomial-ring
multiplication, key derivation, salt derivation, AES lambda expansion, retry
transcript, signature encoding, or official dimensions.

## Educational parameters and schedule

```text
q=16, n=12, v=8, o=4, m=6
k=2: 6 equations x 8 unknown oil values
k=3: 6 equations x 12 unknown oil values
k=4: 6 equations x 16 unknown oil values; 10-term educational Cauchy schedule
```

For `k=2,3,4`, `E` is the Cauchy-derived `6 x r` matrix documented in
[MATHEMATICAL_DESIGN.md](MATHEMATICAL_DESIGN.md), where `r=k(k+1)/2`.
Term columns are all diagonal pairs first, then cross pairs in lexicographic
order. The matrices are educational MDS matrices, not official MAYO constants.

For public vectors `S=(s_0,...,s_(k-1))`, define

```text
Q_(i,i) = P(s_i)
Q_(i,j) = P'(s_i,s_j), i<j
W_E(S)[a] = sum_l E[a,l] * Q_l(S)[a].
```

The challenge defines `d`, target `t`, and linear maps `Lambda_i`:

```text
d = SHAKE256("EDU-MAYO/message/v1" || len(message)_64be || message, 32)
z = SHAKE256("EDU-MAYO/challenge/v1" || k_byte || d || salt, 6+72k nibbles)
t = z[0:6]
the remaining elements are parsed into k matrices Lambda_i, each 6 x 12
L(S;d,salt) = sum_i Lambda_i * s_i
```

SHAKE output bytes are converted to GF(16) by taking low nibble then high
nibble; this is unbiased because every nibble is used directly. The signature
relation is:

```text
W_E(S) + L(S; d, salt) = t.
```

All sums and subtractions are in characteristic two. The salt is 16 bytes
sampled with `secrets.token_bytes` by default; tests may inject deterministic
randomness explicitly.

## Signing linear system

Let `O` be the secret `8 x 4` oil-subspace matrix. For each of `k` vectors,
choose a vinegar vector `v_i in GF(16)^8`, and seek oil values
`x_i in GF(16)^4` such that

```text
s_i = (v_i + O*x_i, x_i).
```

Put all vinegar-only vectors into `S0`. An oil variable `x_(i,j)` contributes
the direction `u_j=(O[:,j], e_j)` to vector `i`. Since `P` vanishes on the
oil subspace, its polar form vanishes on any pair of oil-subspace directions.
Thus no quadratic oil-only term remains in the whipped expression. The
hash-derived `L` is linear by construction. The complete signing function is
therefore affine in the `4k` unknowns.

For each coordinate direction `q`, evaluate the full public relation at
`S0+u_q`, and let `b=F(S0)`:

```text
A[:,q] = F(S0 + u_q) + b
A*x = t + b.
```

The matrix dimensions are `A in GF(16)^(6 x 4k)` and target
`t+b in GF(16)^6`. The code uses finite-field Gaussian elimination. If the
system is inconsistent, it samples fresh vinegar vectors and retries up to
`max_attempts`. A unique or underdetermined consistent result is accepted.
For underdetermined systems, free variables are set to zero; this is a valid
representative, not a failure. The implementation then constructs every
`s_i`, independently re-evaluates the relation, and refuses to encode if the
equation does not hold.

## Signature encoding

The detached educational signature is:

```text
EDUS || version(1 byte) || k(1 byte) || pack_nibbles(s_0||...||s_(k-1)) || salt(16 bytes)
```

Nibbles are low-first within each byte. The payload is exactly `12k` elements
(12 bytes for `k=2`, 18 bytes for `k=3`); the fixed header and salt make the
total lengths 34 and 40 bytes. Decoder rejects unknown magic/version/k,
truncation, and trailing data. This format is custom and not interoperable with
MAYO.

## Public verification

Bob needs only `(message, signature, public_key)`:

1. Strictly decode the versioned signature and extract `k`, `S`, and salt.
2. Recompute the length-prefixed message digest and challenge stream.
3. Compute `P(s_i)` for every diagonal term.
4. Compute `P'(s_i,s_j)` for each pair.
5. Apply the same Cauchy schedule and add the same challenge-derived linear
   term.
6. Accept iff the six-element result exactly equals `t`.

Changing the message changes the digest and challenge; changing a signature
coordinate changes the public relation. Malformed encodings are rejected
without raising to the caller. A wrong public key causes the equation check to
fail for the tested cases.

## Limits

- The relation is a custom educational signature construction, not a formal
  MAYO parameter adaptation.
- No security, constant-time behavior, EUF-CMA property, or production
  suitability is claimed.
- `k=4` is a custom educational Cauchy-whipped mode; see
  [K4_MATHEMATICAL_FEASIBILITY.md](K4_MATHEMATICAL_FEASIBILITY.md).
- See [FOUNDATION_AUDIT.md](FOUNDATION_AUDIT.md) and
  [PROGRESS.md](PROGRESS.md) for audited foundations, tests, and current status.
