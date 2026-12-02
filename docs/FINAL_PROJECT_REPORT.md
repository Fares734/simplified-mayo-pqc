# Final Project Report

> **Scope warning:** This is an educational GF(16) multivariate construction
> inspired by ideas associated with MAYO. It is not an official MAYO
> implementation, does not interoperate with MAYO, and makes no security or
> post-quantum security claim.

## 1. Introduction and objectives

The project builds an inspectable academic laboratory for small-field
multivariate signatures. Its objectives are to implement GF(16) arithmetic,
finite-field linear solving, UOV-style oil-subspace maps, a MAYO-inspired
diagonal/polar coupling for `k=2,3,4`, signing, public verification, and an
Alice/Bob/Eve demonstration. It also checks mathematical invariants with
independent tests and provides reproducible, non-cryptographic benchmarks.

The professor's parameters are represented as `q=16`, `v=8`, `o=4`,
`n=v+o=12`, and `m=6`. The `k=4` schedule uses an explicitly custom extended
Cauchy matrix and a `6 x 16` educational signing system; it is not an official
MAYO mode.

## 2. Post-quantum cryptography background

Post-quantum cryptography studies public-key constructions intended to resist
known classical and quantum attacks. Multivariate public-key cryptography
uses systems of polynomial equations over finite fields; signature security
is typically tied to the difficulty of recovering structured secret
information from public quadratic maps or solving related MQ systems.

The fact that a construction is multivariate does not itself establish
quantum resistance or security. Parameters, exact algorithms, cryptanalysis,
constant-time implementation, key generation, and standardized transcripts
all matter. This project uses toy parameters far below cryptographic
requirements and should only be used for learning and coursework.

## 3. UOV and MAYO mathematical foundations

### Classical UOV structure

Let a secret map have `m` quadratic components over a finite field, with
`v` vinegar variables and `o` oil variables. Its secret equations omit
oil-oil quadratic terms. After fixing the vinegar values, the system is
linear in the oil variables. A secret affine coordinate transform hides the
distinguished oil subspace in the public map. The security and exact signing
algorithm depend on a full parameter set and key construction, not merely on
this sketch.

For a quadratic map `P`, its polar form in characteristic two is

```text
P'(x,y) = P(x+y) + P(x) + P(y).
```

It is symmetric bilinear; diagonal-square terms cancel.

### MAYO distinction

MAYO is a specified multivariate signature construction related to UOV that
couples several evaluations through a designed whipping operation. Its
Round 3 construction uses its own quotient-polynomial algebra, parameterized
whipping polynomial, transcript, signing derivation, and signature format.
This project replaces those components with GF(16) field-vector Cauchy
matrices and a custom public transcript. It preserves a pedagogical
diagonal/polar coupled relation, not the official algorithm.

The official Round 3 document is
[MAYO Round 3 specification](https://pqmayo.org/assets/specs/mayo-round3.pdf);
the reference implementation is [MAYO-C](https://github.com/PQCMayo/MAYO-C).
The project's detailed mathematical comparison is in
[MAYO_VS_UOV_ANALYSIS.md](MAYO_VS_UOV_ANALYSIS.md).

## 4. GF(16) implementation

Field elements are integers `0..15` in the polynomial basis modulo

```text
x^4 + x + 1   (0x13).
```

Addition and subtraction are XOR. Multiplication is polynomial multiplication
and reduction modulo `0x13`; all nonzero elements have inverses. Nibble
packing is low-nibble first, with canonical zero padding for odd element
counts. The implementation and exhaustive field/property tests are in
[gf16.py](../src/simplified_mayo/gf16.py) and
[test_gf16.py](../tests/test_gf16.py).

## 5. Software architecture

```mermaid
flowchart TD
    KG[Key generation: O, P1, P2, derived P3] --> SK[Secret key]
    KG --> PK[Public quadratic map]
    MSG[Message + salt] --> H[Domain-separated SHAKE transcript]
    H --> C[Target t and linear maps Lambda]
    SK --> S[Signer: random vinegars + affine oil system]
    C --> S
    S --> SIG[Encoded signature: vectors + salt]
    MSG --> V[Verifier: decode and recompute relation]
    PK --> V
    SIG --> V
    V --> ACCEPT[Accept iff six equations match]
```

The implementation separates field operations, linear algebra, quadratic
maps, key generation, transcript derivation, signing, verification,
demonstration, and benchmarking. Runtime dependencies are from the Python
standard library; pytest is an optional test dependency. Qiskit is not used.

## 6. Key generation

The educational key generator samples `O in GF(16)^(8 x 4)`, and six random
upper-triangular `P1` blocks and six `P2` blocks. It derives each `P3` so

```text
P_a(O*x, x) = 0 for every x in GF(16)^4, for a=0,...,5.
```

The public map has `n=12` inputs and `m=6` outputs; the secret data contains
the same public blocks plus `O`. This is a direct educational representation,
not official MAYO key generation or a general coordinate-transform key
scheme. The oil-monomial cancellations and public evaluation are checked
independently in [test_keys.py](../tests/test_keys.py).

## 7. Signature generation

The message digest is

```text
d = SHAKE256("EDU-MAYO/message/v1" || len(message)_64be || message, 32).
```

A 16-byte salt comes from `secrets` by default. A domain-separated SHAKE
stream yields a target `t in GF(16)^6` and `k` linear maps
`Lambda_i in GF(16)^(6 x 12)`. For `S=(s_0,...,s_(k-1))`, the custom
relation is

```text
W_E(S) + sum_i Lambda_i*s_i = t,
```

where `W_E` combines `P(s_i)` and `P'(s_i,s_j)` with the educational
`6 x r` Cauchy schedule, `r=k(k+1)/2`.

For signing, choose vinegar values `v_i in GF(16)^8`, and solve for
`x_i in GF(16)^4` with

```text
s_i = (v_i + O*x_i, x_i).
```

The oil-subspace identity makes the relation affine in the `4k` oil
unknowns. The solver builds a `6 x 8` system for `k=2` and a `6 x 12` system
for `k=3`. Inconsistent systems retry with fresh vinegars; a consistent
underdetermined system is accepted, then the final relation is re-evaluated.

The fixed custom format is `EDUS || version || k || packed(12k nibbles) ||
salt`: 34 bytes for `k=2`, 40 bytes for `k=3`. It is not the MAYO signature
format. See [SIGNING_AND_VERIFICATION.md](SIGNING_AND_VERIFICATION.md).

## 8. Signature verification

Bob's verifier needs only the message, encoded signature, and public key. It
checks the exact encoding, recomputes the digest/challenge, evaluates the
public diagonal and polar terms and linear maps, and accepts iff all six
outputs equal the target. Bad encodings and invalid public-key structures are
rejected. Independent test-side transcript and public-equation code verifies
signatures without simply calling the signer's relation function.

## 9. Alice/Bob/Eve demonstration

Alice generates a key pair and signs a message for each supported `k`.
Bob accepts the original. Eve's modified message, modified signature, and
malformed signature are rejected. The runnable command is
`python -m simplified_mayo.demo`; the workflow is described in
[ALICE_BOB_EVE_WORKFLOW.md](ALICE_BOB_EVE_WORKFLOW.md).

## 10. Security analysis and limitations

- Not official MAYO, not a standard parameter set, and no MAYO
  interoperability.
- No EUF-CMA, post-quantum, or production-security claim.
- Tiny parameters (`GF(16), v=8, o=4, m=6`) are for classroom illustration.
- Python arithmetic is not constant-time.
- Educational Cauchy coefficients and hash/salt choices do not establish
  protocol security.
- `k=4` is a separate educational Cauchy-whipped mode; it makes no official
  MAYO or security claim.
- Key objects have no wire serializer. Key-size figures are theoretical
  packed coefficient payload equivalents, not encoded key lengths.
- The construction is suitable for testing algebra and demonstrating
  accept/reject flow, not authentication.

## 11. Benchmark results

The recorded run used 20 samples per `k` on CPython 3.14.2 / Windows 11 /
Intel64 Family 6 Model 140, with one warm-up per mode and the same 41-byte
message. Full methodology and limitations are in
[BENCHMARK_METHODOLOGY.md](BENCHMARK_METHODOLOGY.md).

| k | Keygen mean | Sign mean | Verify mean | Public payload | Secret payload | Signature |
|---:|---:|---:|---:|---:|---:|---:|
| 2 | 6.6878 ms | 50.3299 ms | 6.9594 ms | 234 B | 250 B | 34 B |
| 3 | 6.4029 ms | 163.5948 ms | 15.0635 ms | 234 B | 250 B | 40 B |
| 4 | 6.4493 ms | 363.0194 ms | 21.8237 ms | 234 B | 250 B | 46 B |

Means accompany medians and standard deviations in
[BENCHMARK_RESULTS.md](BENCHMARK_RESULTS.md); raw samples and charts are
available under `benchmarks/results/`.

![Timing comparison](../benchmarks/results/timings.svg)

![Payload-size comparison](../benchmarks/results/sizes.svg)

## 12. Comparison with liboqs

The configured environment had no `oqs` binding, `oqs` CLI, or discoverable
native liboqs library, so no local version or enabled-algorithm query and no
local timing comparison was possible.

As checked on 2026-11-28, the moving upstream liboqs algorithm listing
includes MAYO and related multivariate signature families UOV and QR-UOV.
The upstream MAYO C header lists `mayo_1`, `mayo_2`, `mayo_3`, and `mayo_5`
with distinct official-family key/signature sizes. They are different,
compiled implementations and use different parameters and formats; this
project's Python timings and key payload equivalents are not comparable.
Sources and exact size values are recorded in
[BENCHMARK_RESULTS.md](BENCHMARK_RESULTS.md).

## 13. Conclusion and future improvements

The project delivers tested GF(16) algebra, an explicit educational
oil-subspace construction, signing and public verification for `k=2,3,4`, an
Alice/Bob/Eve demonstration, and reproducible benchmark artifacts. Its
academic value is in showing finite-field arithmetic, algebraic
linearization, strict encoding, and the difference between a related
teaching model and a specified cryptographic scheme.

Future work could validate the documentation commands on Python 3.13.2,
repeat measurements on a controlled host, define a fully versioned key
serialization format, and demonstrate official MAYO only through a pinned,
independently validated liboqs build. None of those changes should relabel or
silently turn this educational construction into official MAYO.

## References

1. [MAYO Round 3 specification](https://pqmayo.org/assets/specs/mayo-round3.pdf).
2. [MAYO-C reference implementation](https://github.com/PQCMayo/MAYO-C).
3. [liboqs supported algorithms](https://github.com/open-quantum-safe/liboqs/blob/main/ALGORITHMS.md).
4. [liboqs MAYO API header](https://github.com/open-quantum-safe/liboqs/blob/main/src/sig/mayo/sig_mayo.h).
