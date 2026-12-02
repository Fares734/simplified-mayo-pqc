# Final Technical Audit

## Result

The final source audit covered all package modules and tests, including finite
field arithmetic, linear algebra, quadratic maps, key generation, hashing,
randomness, signature encoding, signing, public verification, the interactive
demo, and the benchmark runner. The complete suite passed: **81 passed in
11.96s**.

This is an educational GF(16) construction inspired by selected MAYO ideas.
It is not the MAYO specification, is not interoperable with MAYO, and is not
suitable for security-sensitive use.

## Organization and consistency

| Module | Responsibility |
|---|---|
| `gf16.py` | Polynomial-basis GF(16) operations, tables, nibble packing |
| `linalg.py` | GF(16) matrix operations, RREF, rank, linear solving |
| `quadratic.py` | Quadratic maps and polar forms |
| `keys.py` | Educational `P1/P2/P3` key generation and oil-subspace property |
| `whipping.py` | Educational Cauchy schedules for `k=2,3,4` |
| `rng.py` | `secrets`-backed defaults and explicit injectable randomness |
| `hashing.py` | Domain-separated message digest and challenge derivation |
| `scheme.py` | Signature representation, relation evaluation, oil-system solve |
| `verification.py` | Public-key-only strict verification |
| `demo.py` | Alice/Bob/Eve demonstration |
| `benchmark.py` | Timed samples, size accounting, CSV/JSON/SVG output |

Key generation constructs an `8 x 4` oil matrix `O`, six `P1` blocks of
dimension `8 x 8`, six `P2` blocks of dimension `8 x 4`, and derives six
`P3` blocks of dimension `4 x 4`. Each key stores the same public blocks;
only the secret key also stores `O`. Signing uses those blocks and `O` to
build the same public quadratic map Bob evaluates. Tests independently check
the public map and the final signature equation rather than relying solely on
the production evaluator.

Oil generation now retries until `O` has full column rank 4. The key test
generates 100 seeded keypairs and verifies `rank(O)=4` for every one.

For `k=2,3,4`, the signer and verifier use the same domain-separated transcript,
six-equation Cauchy-whipped diagonal/polar relation, and custom signature
encoding. The signing solver handles consistent underdetermined systems as
valid and retries only inconsistent systems. `k=4` uses a `6 x 10`
superregular schedule and a `6 x 16` affine oil system.

## Input handling, errors, and serialization

- GF(16) values and public-key block shapes are validated before use.
- Signature decoding checks type, magic, version, `k`, exact length, and
  canonical nibble padding. Verification rejects malformed input with
  `False`; signing reports invalid arguments or exhausted retries explicitly.
- RNG outputs are checked. Random-vector and byte-request lengths now reject
  booleans and non-integers instead of treating `True` as length one.
- Signature serialization is defined and has exact sizes: 34 bytes for
  `k=2`, 40 bytes for `k=3`.
- Public and secret keys do **not** have a wire serializer. Reported key sizes
  are canonical packed-field payload byte-equivalents only, with no framing,
  metadata, or Python object overhead. They must not be presented as encoded
  key sizes.

## Randomness and secret-data exposure

Production defaults use Python's OS-backed `secrets` functions for key
generation, salt, and vinegar choices. Deterministic randomness is injected
explicitly and exists only in tests; it is not the default path.

The audit found that a default `SecretKey` dataclass representation would
include its `oil_subspace` values when printed. `SecretKey.__repr__` now
returns `SecretKey(<redacted>)`, and a regression test checks both direct
secret-key and enclosing key-pair representations. Application logging and
the Alice/Bob/Eve demo do not print key contents. Secret fields remain
deliberately accessible to code that holds the object; callers must not
serialize or log those fields themselves.

## Dependencies and runtime

Runtime scheme and benchmark code use only the Python standard library. The
optional `test` extra contains pytest. Graphs are SVG written directly by the
benchmark module; no plotting package was added. Qiskit is not part of this
project's dependencies or execution path.

The verified workspace interpreter was CPython 3.14.2 on Windows 11
(Intel64 Family 6 Model 140 Stepping 1; 8 logical CPUs). The project declares
Python `>=3.13`, but Python 3.13.2 itself was not available for this run.

## liboqs availability

In the configured project environment, the `oqs` Python module was absent;
the `oqs` executable and a native library discoverable as `liboqs` were also
absent (`find_spec`, `shutil.which`, and `ctypes.util.find_library` each
returned `None`). The environment's installed-package list contained no
liboqs distribution. Consequently this audit could not query local enabled
algorithm names or run a local liboqs comparison.

Upstream liboqs documentation checked on 2026-11-28 lists MAYO, UOV, and
QR-UOV signature families. Upstream availability does not establish that a
specific release or local build has them enabled. See
[BENCHMARK_RESULTS.md](BENCHMARK_RESULTS.md) and
[FINAL_PROJECT_REPORT.md](FINAL_PROJECT_REPORT.md).

## Known limitations

- The construction uses deliberately tiny parameters (`GF(16)`, `v=8`,
  `o=4`, `m=6`), educational Cauchy coefficients, a custom transcript, and a
  custom signature format. It makes no security or post-quantum security
  claim.
- Python arithmetic is not constant-time.
- Keys have no actual encoded format; key-byte figures are explicitly
  coefficient-payload equivalents.
- Timing varies substantially across samples; results are for this one
  interpreter and host, not a general performance claim.
- `random_invertible_matrix` is not used by current key generation. It
  constructs invertible matrices by elementary row operations but is not a
  uniform sampler over the full general linear group.

## Final validation

```text
81 passed in 11.96s
```

The Alice/Bob/Eve command accepted the original for both supported modes and
rejected the modified message, modified signature, and malformed signature
for both modes. The 20-sample-per-configuration benchmark generated and
verified all signatures before writing its CSVs and graphs.

## Related audit records

- [FOUNDATION_AUDIT.md](FOUNDATION_AUDIT.md) — field, solver, quadratic-map,
  oil-subspace, and whipping audit.
- [SIGNING_AND_VERIFICATION.md](SIGNING_AND_VERIFICATION.md) — complete
  educational signature relation and format.
- [PROGRESS.md](PROGRESS.md) — milestone and final QA status.
