# Simplified MAYO Multivariate Signature Laboratory

This repository is an educational Python implementation of foundational
multivariate Oil-and-Vinegar components in GF(16), with parameters
`v=8`, `o=4`, `n=12`, `m=6`, and whipping-schedule experiments for
`k=2`, `k=3`, and `k=4`.

## Scope

The project implements field arithmetic, finite-field linear algebra, quadratic
maps, secret oil subspaces, polar forms, educational whipping schedules, and a
toy signing/verification workflow for `k=2,3`. It is not the NIST MAYO
specification and is not cryptographically secure; do not use it for
authentication or production security.

For `k=2` and `k=3`, the project defines a Cauchy-derived MDS matrix for the
MAYO-style term dimensions and a fully specified educational message/salt
transcript. These are not constants or algorithms from the official MAYO
specification. `k=4` is unsupported for signing: ten required term columns
cannot fit in six equations, so no whipping matrix or signature mode is
provided.

## Development status

Milestones, test results, and remaining limitations are recorded in
[docs/PROGRESS.md](docs/PROGRESS.md). The mathematical details are in
[docs/SIGNING_AND_VERIFICATION.md](docs/SIGNING_AND_VERIFICATION.md).
The final source audit, benchmark method/results, and academic project report
are in [docs/FINAL_TECHNICAL_AUDIT.md](docs/FINAL_TECHNICAL_AUDIT.md),
[docs/BENCHMARK_METHODOLOGY.md](docs/BENCHMARK_METHODOLOGY.md),
[docs/BENCHMARK_RESULTS.md](docs/BENCHMARK_RESULTS.md), and
[docs/FINAL_PROJECT_REPORT.md](docs/FINAL_PROJECT_REPORT.md).

## Setup

Python 3.13.2 or a compatible Python 3.13 interpreter is expected.

```powershell
py -3.13 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e ".[test]"
python -m pytest
python -m simplified_mayo.demo
python -m simplified_mayo.benchmark --iterations 20 --output-dir benchmarks\results
```

The demo shows Alice signing, Bob accepting the original, and Bob rejecting
Eve's modified message/signature for `k=2` and `k=3`.

The benchmark runs the same message and environment for `k=2` and `k=3`,
alternates their measurement order, performs one unrecorded warm-up per mode,
and writes raw samples, summaries, environment metadata, and SVG comparison
graphs under `benchmarks\results`. Key-size values are canonical packed-field
payload sizes, not an implemented key wire format. See
[docs/BENCHMARK_METHODOLOGY.md](docs/BENCHMARK_METHODOLOGY.md) and
[docs/BENCHMARK_RESULTS.md](docs/BENCHMARK_RESULTS.md).

All commands use the project's local `.venv`; Qiskit is not installed or
modified by this project.
