# Benchmark Results

## Summary

Measured in one run with **20 samples per configuration**, after one excluded
warm-up per `k`. Times are milliseconds. Dispersion is sample standard
deviation. See the methodology for timing boundaries and payload-size
definitions.

| k | Key generation mean ± SD (median) | Signing mean ± SD (median) | Verification mean ± SD (median) | Public key payload | Secret key payload | Signature |
|---:|---:|---:|---:|---:|---:|---:|
| 2 | 5.3696 ± 1.4459 (4.8796) | 47.8144 ± 11.9569 (41.4551) | 6.5366 ± 2.3326 (5.7878) | 234 B | 250 B | 34 B |
| 3 | 5.6213 ± 2.0108 (4.5106) | 148.4098 ± 31.0982 (138.2677) | 12.6041 ± 2.5291 (11.8502) | 234 B | 250 B | 40 B |

Key byte counts are packed-field payload equivalents, not actual key
serialization sizes. Signature byte counts are the actual custom encoded
format. None of these sizes or timings describe official MAYO.

## Graphs

![Mean operation times; each operation panel has its own scale](../benchmarks/results/timings.svg)

![Packed payload sizes](../benchmarks/results/sizes.svg)

## Generated data

- [Raw samples CSV](../benchmarks/results/raw_measurements.csv)
- [Summary CSV](../benchmarks/results/summary.csv)
- [Environment JSON](../benchmarks/results/environment.json)
- [Timing graph SVG](../benchmarks/results/timings.svg)
- [Size graph SVG](../benchmarks/results/sizes.svg)

The CSV files contain 40 measured rows in total (20 for each supported `k`).
The benchmark verified each generated signature before writing its sample.

## Interpretation and caveats

In this run, `k=3` took longer on average than `k=2` for signing and
verification. Its oil system has 12 rather than 8 unknowns and its transcript
and signature contain more elements. These are observed results, not a
security/performance tradeoff claim. Key generation and the logical key
payload sizes are independent of `k` in this implementation.

The run showed meaningful host/runtime variation, especially for `k=3`
signing and verification. The figures come from one Windows machine and one
Python 3.14.2 interpreter, without CPU isolation or frequency control. They
should be reproduced on the target presentation machine before making any
broader performance claims. `k=4` was excluded because it has no signer.

## liboqs comparison

The project's configured Python environment contained no liboqs Python
binding (`oqs`), no `oqs` command, and no discoverable native `liboqs`
library. No installed version or locally enabled algorithm list could
therefore be queried, and no performance comparison was run.

The upstream liboqs `main` documentation inspected on 2026-11-28 lists MAYO,
UOV, and QR-UOV among integrated signature families. The upstream MAYO C API
header lists four official-family variants with these encoded sizes:

| Upstream liboqs MAYO variant | Public key | Secret key | Signature |
|---|---:|---:|---:|
| `mayo_1` | 1,456 B | 24 B | 464 B |
| `mayo_2` | 2,928 B | 24 B | 239 B |
| `mayo_3` | 2,986 B | 32 B | 681 B |
| `mayo_5` | 5,554 B | 40 B | 964 B |

These are source-header constants from the moving upstream `main` branch, not
evidence that any particular release or local build has those variants
enabled. They are shown only to distinguish official-family format sizes from
this project's 234/250-byte coefficient payload equivalents and 34/40-byte
custom signatures. The parameter sets, key formats, signing algorithms,
implementations, and security properties are fundamentally different; direct
timing or security comparison would be misleading.

References: [liboqs supported algorithms](https://github.com/open-quantum-safe/liboqs/blob/main/ALGORITHMS.md#signature-schemes),
[liboqs MAYO API sizes](https://github.com/open-quantum-safe/liboqs/blob/main/src/sig/mayo/sig_mayo.h),
[liboqs README](https://github.com/open-quantum-safe/liboqs/blob/main/README.md).
