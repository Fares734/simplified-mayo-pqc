# Simplified MAYO Project Plan

## 1. Review of the supplied material

### Professor's assignment

The assignment specifies:

- GF(16);
- `o = 4` oil variables;
- `v = 8` vinegar variables;
- `m = 6` public equations;
- `k in {2, 3, 4}` evaluations;
- a quadratic Oil-and-Vinegar (UOV) trapdoor;
- signing with random vinegar variables and Gaussian elimination;
- verification against a hashed message;
- modified-message and modified-signature rejection;
- optional comparison with liboqs.

The assignment is explicit about the small dimensions but does not fully specify the
quadratic representation, the way the `k` evaluations are combined, the secret
coordinate transform, the hash-to-field mapping, or the signature serialization.

### Qiskit installation guide

The guide covers Python setup, a virtual environment, Qiskit 2.5.2,
`qiskit-aer`, Jupyter, and basic Qiskit imports. It is installation and quantum
tooling context only. It does not provide MAYO mathematics and should not become
a runtime dependency of the cryptographic implementation.

### Lab0 notebook

Lab0 demonstrates basic quantum gates, registers, circuit visualization,
state-vector evolution, and measurement using Qiskit and Aer. It is suitable as
general course context but has no direct relevance to GF(16) or post-quantum
signature implementation.

### Lab1 notebook

Lab1 contains:

- an Aer-based QRNG example;
- a quantum SUM/CARRY construction and reversible adder;
- inverse QFT circuits;
- a large amount of Qiskit-specific visualization code.

The QRNG is the only notebook component relevant as an optional future extension.
The adder and QFT examples do not implement or validate MAYO.

## 2. MAYO versus UOV

UOV has a divided variable space: secret variables are `(vinegar, oil)`. Its
secret quadratic map has no quadratic oil-oil terms. Once vinegar variables are
chosen randomly, every equation becomes affine/linear in the oil variables.
Signing therefore reduces to solving a linear system. A secret linear change of
coordinates hides this structure in the public map.

MAYO retains this Oil-and-Vinegar family of ideas, but a real MAYO construction
uses a smaller public quadratic map plus polar-form/emulated evaluations so that
`k` evaluations create a larger effective signing system. The real construction
is not a simple "add `k` UOV maps" mechanism and has substantial domain
separation, compression, and security details.

The main differences for this project are:

| Aspect | Standard UOV | Real MAYO | This educational project |
|---|---|---|---|
| Secret trapdoor | Oil variables vanish from oil-oil terms | Oil-and-Vinegar plus emulation/polar structure | Direct educational oil subspace `O`; no generic coordinate transform |
| Public map | Map in public coordinates | Smaller map with polar whipping | Block map `P` vanishing on the secret oil subspace |
| Multiple evaluations | Not required | Central diagonal-and-polar whipping | Educational Cauchy schedules for `k=2,3,4` |
| Intended security | Scheme-family parameter dependent | NIST post-quantum candidate | None |

This project must be described as an educational simplification, not as an
implementation of the NIST Round 3 MAYO specification and not as a secure
post-quantum signature scheme. Educational `k=2,3,4` signers and public
verifiers are implemented; `k=4` is an explicitly custom Cauchy-whipped mode.

## 3. Sources used for the research summary

- NIST PQC Digital Signature process:
  https://csrc.nist.gov/projects/post-quantum-cryptography
- MAYO specification portal:
  https://pqmayo.org/
- liboqs signature algorithm registry:
  https://github.com/open-quantum-safe/liboqs/tree/main/docs/algorithms/sig
- liboqs MAYO metadata:
  https://github.com/open-quantum-safe/liboqs/blob/main/docs/algorithms/sig/mayo.md
- liboqs UOV metadata:
  https://github.com/open-quantum-safe/liboqs/blob/main/docs/algorithms/sig/uov.md

The liboqs metadata should be treated as a snapshot that is rechecked when the
benchmark is run. Internet information must not be assumed to match the version
installed on the user's machine.

## 4. Missing details and proposed conventions

The following convention is proposed for implementation; it is not claimed to
match the official MAYO specification.

### Parameters

- Field: GF(16), polynomial basis over `F2`.
- `v = 8`
- `o = 4`
- `n = v + o = 12`
- `m = 6`
- `k in {2, 3, 4}`

### Field representation

Represent each field element as a 4-bit integer `0..15`. The proposed polynomial
for GF(16) is `x^4 + x + 1`. Generate multiplication by polynomial multiplication
and reduction modulo that polynomial. Maintain explicit addition, multiplication,
inverse, and exponentiation tables for verification and performance.

### Quadratic maps

Store a quadratic map as per-equation coefficients:

- an upper-triangular quadratic matrix;
- an affine linear vector;
- a constant term.

For each equation `i`, evaluate:

`F_i(x) = c_i + sum_j b[i][j] x[j] + sum_(j<=l) A[i][j][l] x[j] x[l]`.

The characteristic-two implementation must avoid an assumption that `x*x`
and cross terms can be represented with ordinary dense matrix terms. A
canonical upper-triangle representation is preferred. Each coefficient must
be independently tested against direct polynomial evaluation.

### Secret map

Generate an oil-subspace matrix `O` of size `v x o = 8 x 4`. Generate the
secret/public `P1` and `P2` blocks and derive `P3` so that every public
component vanishes on `(O*x, x)`. The public key contains `P1`, `P2`, and
`P3` or their compact seed representation; the secret key contains the
seed/O-subspace data needed to expand and sign.

A generic invertible change-of-coordinate matrix `T` may be covered as a
separate educational coordinate-hiding exercise. It is not required and must
not replace the block oil-subspace formula in the main implementation.

### `k` evaluations

The implementation must use MAYO's whipped polar construction:

`P*(S) = sum(Eii P(si)) + sum(Eij P'(si,sj))`.

This includes a diagonal term for every evaluation and a polar term for every
pair. It must not implement `P(s1)+...+P(sk)` as a stand-in for official MAYO.
For the toy assignment, the `k=2,3,4` coefficient schedules are
Cauchy-derived educational matrices with every relevant square minor nonzero,
not official MAYO coefficients. `k=4` uses a `6 x 10` superregular schedule
and a `6 x 16` affine signing system. The educational implementation specifies its own SHAKE-derived linear term,
salt handling, and transcript in
[SIGNING_AND_VERIFICATION.md](SIGNING_AND_VERIFICATION.md); these are explicit
departures from Round 3.

Signing chooses `k` vinegar vectors and solves for `k*o` oil variables:

`A*x = y`,

where `A` has `m=6` rows. The expected dimensions are:

| k | Unknown oil variables | Public equations | Coordinate payload | Encoded educational signature |
|---|---:|---:|---:|---:|
| 2 | 8 | 6 | 12 bytes | 34 bytes |
| 3 | 12 | 6 | 18 bytes | 40 bytes |
| 4 | 16 | 6 | 24 bytes | 46 bytes |

The proposed padding is nibble packing.

`k=4` does not have full column rank as a `6 x 10` schedule, but it can be
full-row-rank and superregular. The implementation therefore uses it only as
a custom educational extension with a `6 x 16` affine solve, not as official
MAYO or a cryptographically established parameter set.

If the linear system is inconsistent, rerun signing with new random vinegars.
If it is solvable but underdetermined, set free variables to zero in the
deterministic teaching implementation. The Gaussian-elimination module must
separate singular and inconsistent outcomes.

### Hashing

The implemented educational transcript uses a length-prefixed 32-byte
SHAKE-256 message digest, a random 16-byte salt, and a second domain-separated
SHAKE stream for the six-element target and `k` matrices of shape `6 x 12`.
See [SIGNING_AND_VERIFICATION.md](SIGNING_AND_VERIFICATION.md) for exact
encoding and deviations from official MAYO. No EUF-CMA claim is made.

### Serialization

The signature stores packed GF(16) values in canonical little-nibble order,
with an `EDUS` magic, version, k, and salt. Public/secret key serialization is
not implemented.

## 5. Algorithmic architecture

```text
mayo_project/
├── src/
│   └── mayo/
│       ├── __init__.py
│       ├── gf16.py
│       ├── linalg.py
│       ├── quadratic.py
│       ├── keys.py
│       ├── scheme.py
│       ├── verification.py
│       ├── hashing.py
│       ├── demo.py
│       ├── serialization.py
│       ├── rng.py
│       ├── cli.py
│       └── benchmark.py
├── examples/
│   └── alice_bob_eve.py
├── scripts/
│   └── benchmark.py
├── tests/
│   ├── test_gf16.py
│   ├── test_linalg.py
│   ├── test_quadratic.py
│   ├── test_keys.py
│   ├── test_scheme.py
│   ├── test_serialization.py
│   └── test_integration.py
├── docs/
│   ├── PROJECT_PLAN.md
│   ├── MATHEMATICAL_DESIGN.md
│   ├── TESTING_AND_DELIVERABLES.md
│   └── LIBOQS_COMPARISON.md
├── pyproject.toml
└── README.md
```

### Module responsibilities

- `gf16.py`: field tables and arithmetic, immutable constants, nibble packing.
- `linalg.py`: row reduction, rank, RREF, rank-specific solve, matrix/vector
  product, independent row/consistency checks.
- `quadratic.py`: coefficient objects, evaluation, composition with linear
  transforms, coefficient transposition/public-map construction.
- `keys.py`: `KeyPair`, secret/public key dataclasses, key generation,
  consistency checks.
- `scheme.py`: `MayoParameters`, target hashing, signing retries, verification,
  tampering helpers.
- `hashing.py`: stable message/domain encoding and hash-to-nibble interface.
- `serialization.py`: versioned canonical encodings and strict decoding.
- `rng.py`: cryptographically secure OS randomness interface for vinegars and
  key generation. Random bytes must be mapped without modulo bias.
- `cli.py`: key generation, signing, verification, and experiment commands.
- `benchmark.py`: timing and key/signature size measurement.

No module that signs or verifies should reach into GF16 internals outside
exported arithmetic operations.

## 6. Implementation roadmap

### Phase A - arithmetic and linear algebra

1. Create the project and test configuration.
2. Implement GF(16) addition, multiplication, exponentiation, inversion, and
   nibble packing.
3. Add table consistency tests and algebraic properties.
4. Implement Gaussian elimination, RREF, rank, nullity, and
   unique/underdetermined/inconsistent solve paths.
5. Publish independent hand-check vectors.

Exit criterion: every field property and small linear-system outcome has a
passing test.

### Phase B - quadratic maps and key generation

1. Implement quadratic coefficient storage and evaluation.
2. Implement random UOV secret-map generation with zero oil-oil coefficients.
3. Implement random invertible oil-subspace data `O`.
4. Implement public-map composition from the `P1`, `P2`, `P3` blocks and verify
   `P(O*x)=0`.
5. Verify key consistency by evaluating public and secret maps in coordinate
   space for every test vector.

Exit criterion: public and secret evaluations agree after coordinate conversion,
and the key generator respects dimensions.

### Phase C - simplified signing and verification

1. Implement hash-to-six-nibble target generation.
2. Implement secret-coordinate vinegar sampling.
3. Build the aggregated linear system for `k*o` unknown oils.
4. Retry with fresh vinegars on inconsistent systems; accept consistent
   underdetermined systems with free variables set to zero.
5. Convert solved secret signatures to public coordinates.
6. Verify by recomputing the whipped polar expression and hash-derived linear
   term, then compare it exactly with the target.

Exit criterion: for `k=2,3,4`, repeated valid signatures verify and tampered
messages/signatures reject.

### Phase D - CLI and Alice/Bob/Eve demonstration

1. Add key, sign, verify, and benchmark subcommands.
2. Create Alice, Bob, and Eve roles.
3. Show a valid signature, changed message, changed nibble, and public-key
   mismatch in separate, reproducible examples.
4. Add an optional seeded demo mode for repeatable vectors; keep production
   randomness OS-backed.

### Phase E - benchmarking and documentation

1. Benchmark all `k` values over fixed warmup and measured rounds.
2. Record mean, median, minimum, maximum, and standard deviation.
3. Serialize and report exact key/signature lengths.
4. Detect local liboqs support rather than assuming algorithm availability.
5. Compare supported parameters and clearly label external data.
6. Complete usage, design, limitations, and test documentation.

## 7. liboqs comparison scope

The comparison may use the local Python binding if available or a small native
adapter. MAYO, as the benchmark's main external scheme, should be tested by
algorithm name discovered at runtime. Also compare another installed multivariate
scheme or a fixed installed lattice scheme where available.

Measure:

- public key bytes;
- secret key bytes;
- signature bytes;
- key-generation time;
- signing time;
- verification time;
- success and API availability.

For the educational implementation, report both serialized key/signature lengths
and in-memory coefficient counts. Do not claim a raw timing comparison is fair
until the implementation language, machine, hardware, process, and build mode
are recorded.

The current liboqs registry identifies MAYO-1, MAYO-2, MAYO-3, and MAYO-5
parameter sets. Their metadata is external reference data and must be recorded
with a liboqs version and commit. It must not be copied into tests as a
hardcoded assumption.
