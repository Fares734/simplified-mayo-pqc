# Benchmark Methodology

## Scope and reproducibility

This benchmark compares only the supported educational configurations
`k=2` and `k=3`. It excludes `k=4`, for which signing is unsupported. It is
not a comparison with official MAYO or any other cryptographic implementation.

From the activated project virtual environment, run:

```powershell
python -m simplified_mayo.benchmark --iterations 20 --output-dir benchmarks\results
```

The runner writes:

- `raw_measurements.csv` — one row per measured configuration/iteration;
- `summary.csv` — means, medians, and sample standard deviations;
- `environment.json` — interpreter, platform, processor, sample count, and
  timing conditions;
- `timings.svg` and `sizes.svg` — dependency-free comparison charts.

Use another positive `--iterations` value for more samples. The generated
files contain no key values or secret material.

## Procedure

- A fixed 41-byte message is used for every sample.
- One unrecorded warm-up is performed for each configuration.
- There are 20 recorded samples per configuration in the reported run.
- The order alternates by iteration (`k=2,3`, then `k=3,2`) to reduce simple
  order bias.
- Each sample independently generates a keypair with the default
  `secrets`-backed randomness. Key generation, signing, and verification are
  timed separately with `time.perf_counter_ns`.
- Signing time includes transcript derivation, salt/vinegar generation,
  linear-system construction and solving, relation re-evaluation, and
  signature encoding. Verification time includes strict decoding, challenge
  derivation, and public equation evaluation.
- The runner verifies every benchmark signature; an invalid result aborts the
  benchmark rather than being recorded as a successful timing.
- For each operation the report gives arithmetic mean, median, and sample
  standard deviation (`n-1` denominator). Raw samples are retained so the
  reader can inspect dispersion and repeat the calculation.

## Size accounting

There is no key wire format in this project. The benchmark reports a
well-defined **packed coefficient payload equivalent**, not serialized keys
or Python object memory:

- Public payload: for each of six equations, `36` upper-triangle `P1`
  coefficients, `32` `P2` coefficients, and `10` upper-triangle `P3`
  coefficients; `6 * (36+32+10) = 468` GF(16) nibbles = **234 bytes**.
- Secret payload: the 468 public coefficients plus the `8 x 4 = 32` nibbles
  in the oil matrix; `500` nibbles = **250 bytes**.
- These values do not vary with `k`, because `k` changes signing and
  signature dimensions, not the educational key representation.
- Signature size is the actual encoded byte length: 34 bytes for `k=2` and
  40 bytes for `k=3`, including the fixed header and 16-byte salt.

No Python object overhead, memory allocator overhead, key framing, or
hypothetical transport format is included in the key figures.

## Experimental environment and limits

The recorded environment is in
[environment.json](../benchmarks/results/environment.json). The run used
CPython 3.14.2, Windows 11, an Intel64 Family 6 Model 140 processor, and
8 logical CPUs. Both configurations ran sequentially in the same process,
environment, and host. No pinned CPU frequency, isolated core, controlled
thermal state, or background-load isolation was available.

This is pure-Python educational code and a single-host, single-run
measurement. It is not a cryptographic benchmark or a reliable estimate for
another machine. The observed sample variation is material, so means are
reported with medians and standard deviations and should not be read as
stable latency guarantees. No implementation or mathematical shortcut was
introduced to improve timings.

The official MAYO source is a compiled, optimized implementation with
different algorithms, parameter sets, and serialization; no apples-to-apples
timing comparison was attempted. The local environment did not contain
liboqs, as documented in [BENCHMARK_RESULTS.md](BENCHMARK_RESULTS.md).
