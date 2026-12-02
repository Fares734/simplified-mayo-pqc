# Testing Strategy and Expected Deliverables

## Unit test strategy

### GF(16)

Test:

- addition equals XOR;
- `a + a = 0`;
- multiplication by zero and one;
- associativity and commutativity;
- distribution of multiplication over addition;
- inverse satisfies `a * inverse(a) = 1`;
- every nonzero element has exactly one inverse;
- every table multiplication agrees with independent polynomial multiplication
  and reduction;
- nibble packing and unpacking are canonical.
- odd-length encodings reject a nonzero unused padding nibble.

### Linear algebra

Test:

- no-solution, unique-solution, and underdetermined systems;
- rank and RREF for non-square matrices;
- all-zero and inconsistent augmented rows;
- a random solvable system with a known solution;
- repeated execution with the fixed RNG seed;
- all free variables are controlled in underdetermined solves;
- coefficient and augmented ranks are separately correct for inconsistent
  systems;
- consistent `6 x 8` and `6 x 12` systems remain underdetermined solutions.

### Quadratic maps

Test:

- direct evaluation against an independent expanded coefficient loop;
- constant, linear, and quadratic terms;
- composition with an invertible coordinate transform;
- secret-map oil-oil coefficients remain zero;
- public/secret consistency for every equation and sample.
- `P'(x,y)` equals `P(x+y)-P(x)-P(y)`;
- polar form symmetry in characteristic two;
- public components vanish on every `O*x`.
- whippings use diagonal and cross terms exactly once.
- all square minors of the educational `k=2` and `k=3` Cauchy schedules are
  nonzero; these are not official MAYO coefficient sets.

### Key generation

Test:

- public and private dimensions;
- oil-subspace matrix dimensions and validity;
- public-map consistency;
- `k`-independent key generation;
- serialization round trips;
- strict rejection of malformed and mismatched keys.

### Signing and verification

Test, for `k=2` and `k=3`, using the educational Cauchy-whipped mechanism:

- repeated valid signatures verify;
- empty and binary messages;
- two variants of a one-nibble message change;
- a changed signature nibble;
- a truncated signature;
- an extra trailing signature nibble;
- wrong public key;
- signing retry behavior when a sampled system is inconsistent;
- reproducible signing in seeded demo mode;
- no secret coefficients are serialized in public keys.

`k=4` is tested as a custom educational Cauchy-whipped signer/verifier.
Invalid values such as `k=5` raise an explicit unsupported-configuration error.

## Property and fuzz testing

Where dependencies are available, use Hypothesis or a bounded randomized test
loop for:

- random invertible matrices;
- random field vectors;
- random quadratic maps;
- public/secret key consistency;
- solve/re-evaluate identities.

No test should rely on probability alone. Each randomized invariant must have
deterministic seed and repetition controls.

## Integration tests

The integration suite runs an end-to-end Alice/Bob/Eve demo for `k=2,3,4` and
asserts:

1. Alice's key pair is consistent.
2. Alice's signature verifies under Bob's public key.
3. Bob rejects Eve's changed message.
4. Bob rejects Eve's changed signature.
5. Bob rejects Eve's malformed signature.

The demonstration is educational and is not evidence of resistance to real
cryptanalysis.

## Benchmarking

Record:

- machine and operating system;
- Python and dependency versions;
- GF(16) implementation mode;
- whether Python or a native build is used;
- warmup count;
- measured rounds;
- mean and median key-generation time;
- mean and median signing time;
- mean and median verification time;
- public, secret, and signature sizes;
- coefficient counts;
- retry count;
- minimum/maximum/standard deviation.

Benchmark data must be machine-specific and must include raw CSV or JSON
output and a short reproducible command.

## liboqs checks

Before benchmarking liboqs:

1. Record the installed liboqs version or commit.
2. Enumerate the locally available signature algorithms.
3. Skip unsupported algorithms explicitly.
4. Prefer runtime metadata over hardcoded support lists.
5. Run each external algorithm through the same round counts and data sizes.
6. Label external timing separately from the educational implementation.

## Current foundation status

The original foundation audit covered Milestones 1-5. Follow-up educational
`k=2,3,4` signing and verification are implemented, including message hashing
and custom signature serialization. `k=4` uses an explicitly custom `6 x 10`
Cauchy schedule and `6 x 16` oil system; it is not official MAYO.

## Expected deliverables

1. **Mathematical report**
   - GF(16) arithmetic;
   - UOV/MAYO distinction;
   - dimensions and `k` analysis;
   - exact educational signing and verification convention;
   - limitations.

2. **Source code**
   - modular implementation;
   - strict public API;
   - secure OS randomness;
   - reproducible demo mode;
   - optional liboqs adapter.

3. **Automated tests**
   - field, linear algebra, key, signing, serialization, and integration tests;
   - known independent vectors;
   - tampering tests.

4. **Demo**
   - Alice key generation/signing;
   - Bob verification;
   - Eve tampering/rejection.

5. **Benchmarks**
   - CSV/JSON raw results;
   - plots or tables;
   - public/secret/signature sizes;
   - signing and verification times.

6. **Final documentation**
   - installation;
   - usage;
   - format description;
   - test commands;
   - security disclaimer;
   - liboqs version and environment.
