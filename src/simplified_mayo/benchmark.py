"""Reproducible, dependency-free benchmarks for the educational scheme."""

from __future__ import annotations

import argparse
import csv
import json
import os
import platform
import statistics
import sys
from dataclasses import dataclass
from pathlib import Path
from time import perf_counter_ns
from typing import Sequence
from xml.sax.saxutils import escape

from .gf16 import pack_nibbles
from .keys import PublicKey, SecretKey, generate_keypair
from .scheme import sign
from .verification import verify


_MESSAGE = b"Educational MAYO-style benchmark message."
_TIMING_FIELDS = ("keygen_ms", "sign_ms", "verify_ms")
_COLORS = {2: "#276FBF", 3: "#F28E2B", 4: "#59A14F"}


@dataclass(frozen=True)
class BenchmarkSample:
    k: int
    iteration: int
    keygen_ms: float
    sign_ms: float
    verify_ms: float
    public_key_packed_payload_bytes: int
    secret_key_packed_payload_bytes: int
    signature_bytes: int


def _public_payload_size(public: PublicKey) -> int:
    """Return canonical packed coefficient bytes, excluding format framing."""
    elements: list[int] = []
    for component in range(len(public.p1)):
        elements.extend(
            public.p1[component][row][column]
            for row in range(8)
            for column in range(row, 8)
        )
        elements.extend(
            value for row in public.p2[component] for value in row
        )
        elements.extend(
            public.p3[component][row][column]
            for row in range(4)
            for column in range(row, 4)
        )
    return len(pack_nibbles(elements))


def _secret_payload_size(secret: SecretKey) -> int:
    """Return public coefficients plus the secret oil matrix as packed nibbles."""
    public_bytes = _public_payload_size(
        PublicKey(p1=secret.p1, p2=secret.p2, p3=secret.p3)
    )
    oil_elements = [value for row in secret.oil_subspace for value in row]
    return public_bytes + len(pack_nibbles(oil_elements))


def _measure_once(k: int, iteration: int) -> BenchmarkSample:
    keygen_start = perf_counter_ns()
    keypair = generate_keypair()
    keygen_ms = (perf_counter_ns() - keygen_start) / 1_000_000

    sign_start = perf_counter_ns()
    encoded_signature = sign(_MESSAGE, keypair.secret, k=k)
    sign_ms = (perf_counter_ns() - sign_start) / 1_000_000

    verify_start = perf_counter_ns()
    is_valid = verify(_MESSAGE, encoded_signature, keypair.public)
    verify_ms = (perf_counter_ns() - verify_start) / 1_000_000
    if not is_valid:
        raise RuntimeError(f"benchmark produced an invalid k={k} signature")

    return BenchmarkSample(
        k=k,
        iteration=iteration,
        keygen_ms=keygen_ms,
        sign_ms=sign_ms,
        verify_ms=verify_ms,
        public_key_packed_payload_bytes=_public_payload_size(keypair.public),
        secret_key_packed_payload_bytes=_secret_payload_size(keypair.secret),
        signature_bytes=len(encoded_signature),
    )


def _summary(samples: Sequence[BenchmarkSample]) -> list[dict[str, int | float]]:
    rows: list[dict[str, int | float]] = []
    for k in (2, 3, 4):
        group = [sample for sample in samples if sample.k == k]
        if not group:
            raise ValueError(f"no samples recorded for k={k}")
        row: dict[str, int | float] = {
            "k": k,
            "iterations": len(group),
        }
        for field in _TIMING_FIELDS:
            values = [getattr(sample, field) for sample in group]
            row[f"{field}_mean"] = statistics.mean(values)
            row[f"{field}_median"] = statistics.median(values)
            row[f"{field}_stdev"] = (
                statistics.stdev(values) if len(values) > 1 else 0.0
            )
        row["public_key_packed_payload_bytes"] = group[0].public_key_packed_payload_bytes
        row["secret_key_packed_payload_bytes"] = group[0].secret_key_packed_payload_bytes
        row["signature_bytes"] = group[0].signature_bytes
        if any(
            sample.public_key_packed_payload_bytes
            != row["public_key_packed_payload_bytes"]
            or sample.secret_key_packed_payload_bytes
            != row["secret_key_packed_payload_bytes"]
            or sample.signature_bytes != row["signature_bytes"]
            for sample in group
        ):
            raise RuntimeError("key or signature sizes varied within one configuration")
        rows.append(row)
    return rows


def _write_timing_svg(path: Path, summary: Sequence[dict[str, int | float]]) -> None:
    width = 960
    panel_height = 112
    height = 90 + panel_height * len(_TIMING_FIELDS)
    elements = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}">',
        '<rect width="100%" height="100%" fill="white"/>',
        '<text x="30" y="34" font-family="Arial" font-size="21" font-weight="bold">'
        "Mean operation time (ms; each panel has its own scale)</text>",
    ]
    for panel_index, field in enumerate(_TIMING_FIELDS):
        top = 60 + panel_index * panel_height
        label = field.removesuffix("_ms").replace("_", " ").title()
        max_value = max(float(row[f"{field}_mean"]) for row in summary)
        scale = 600 / max_value if max_value > 0 else 0
        elements.append(
            f'<text x="30" y="{top + 18}" font-family="Arial" font-size="16" '
            f'font-weight="bold">{escape(label)}</text>'
        )
        for row_index, row in enumerate(summary):
            k = int(row["k"])
            y = top + 32 + row_index * 31
            value = float(row[f"{field}_mean"])
            bar_width = max(1.0, value * scale) if value > 0 else 0.0
            elements.extend(
                [
                    f'<text x="30" y="{y + 16}" font-family="Arial" font-size="14">'
                    f"k={k}</text>",
                    f'<rect x="80" y="{y}" width="{bar_width:.2f}" height="21" '
                    f'fill="{_COLORS[k]}"/>',
                    f'<text x="{90 + bar_width:.2f}" y="{y + 16}" '
                    f'font-family="Arial" font-size="13">{value:.4f}</text>',
                ]
            )
        elements.append(
            f'<line x1="80" y1="{top + 94}" x2="700" y2="{top + 94}" '
            'stroke="#555" stroke-width="1"/>'
        )
    elements.append("</svg>")
    path.write_text("\n".join(elements), encoding="utf-8")


def _write_size_svg(path: Path, summary: Sequence[dict[str, int | float]]) -> None:
    labels = (
        ("public_key_packed_payload_bytes", "Public key payload"),
        ("secret_key_packed_payload_bytes", "Secret key payload"),
        ("signature_bytes", "Signature"),
    )
    width = 960
    height = 350
    max_value = max(float(row[field]) for row in summary for field, _ in labels)
    scale = 620 / max_value if max_value > 0 else 0
    elements = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}">',
        '<rect width="100%" height="100%" fill="white"/>',
        '<text x="30" y="34" font-family="Arial" font-size="21" font-weight="bold">'
        "Packed payload size (bytes; key framing excluded)</text>",
    ]
    for index, (field, label) in enumerate(labels):
        top = 58 + index * 92
        elements.append(
            f'<text x="30" y="{top + 17}" font-family="Arial" font-size="16" '
            f'font-weight="bold">{escape(label)}</text>'
        )
        for row_index, row in enumerate(summary):
            k = int(row["k"])
            value = float(row[field])
            y = top + 27 + row_index * 27
            bar_width = max(1.0, value * scale) if value > 0 else 0.0
            elements.extend(
                [
                    f'<text x="30" y="{y + 15}" font-family="Arial" font-size="14">'
                    f"k={k}</text>",
                    f'<rect x="80" y="{y}" width="{bar_width:.2f}" height="19" '
                    f'fill="{_COLORS[k]}"/>',
                    f'<text x="{90 + bar_width:.2f}" y="{y + 15}" '
                    f'font-family="Arial" font-size="13">{int(value)}</text>',
                ]
            )
    elements.append("</svg>")
    path.write_text("\n".join(elements), encoding="utf-8")


def run_benchmarks(
    iterations: int = 20,
    output_dir: str | Path = Path("benchmarks") / "results",
) -> tuple[Path, ...]:
    """Run paired k=2/k=3/k=4 samples and write raw data, summaries, metadata, and SVGs."""
    if (
        not isinstance(iterations, int)
        or isinstance(iterations, bool)
        or iterations < 1
    ):
        raise ValueError("iterations must be a positive integer")
    destination = Path(output_dir)
    destination.mkdir(parents=True, exist_ok=True)

    for k in (2, 3, 4):
        _measure_once(k, iteration=0)

    samples: list[BenchmarkSample] = []
    for iteration in range(1, iterations + 1):
        order = (2, 3, 4) if iteration % 2 else (4, 3, 2)
        for k in order:
            samples.append(_measure_once(k, iteration))
    samples.sort(key=lambda sample: (sample.k, sample.iteration))
    summary = _summary(samples)

    raw_path = destination / "raw_measurements.csv"
    raw_fields = tuple(BenchmarkSample.__dataclass_fields__)
    with raw_path.open("w", newline="", encoding="utf-8") as raw_file:
        writer = csv.DictWriter(raw_file, fieldnames=raw_fields)
        writer.writeheader()
        writer.writerows(sample.__dict__ for sample in samples)

    summary_path = destination / "summary.csv"
    summary_fields = list(summary[0])
    with summary_path.open("w", newline="", encoding="utf-8") as summary_file:
        writer = csv.DictWriter(summary_file, fieldnames=summary_fields)
        writer.writeheader()
        writer.writerows(summary)

    environment_path = destination / "environment.json"
    environment_path.write_text(
        json.dumps(
            {
                "python": sys.version,
                "implementation": platform.python_implementation(),
                "platform": platform.platform(),
                "processor": platform.processor() or platform.machine(),
                "logical_cpu_count": os.cpu_count(),
                "iterations_per_configuration": iterations,
                "warmup_iterations_per_configuration": 1,
                "timing_clock": "time.perf_counter_ns",
                "message_bytes": len(_MESSAGE),
                "k_values": [2, 3, 4],
                "randomness": "default secrets-backed system randomness",
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )

    timing_path = destination / "timings.svg"
    _write_timing_svg(timing_path, summary)
    size_path = destination / "sizes.svg"
    _write_size_svg(size_path, summary)
    return raw_path, summary_path, environment_path, timing_path, size_path


def main(argv: Sequence[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--iterations",
        type=int,
        default=20,
        help="measured samples per k (default: 20)",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("benchmarks") / "results",
        help="directory for CSV, environment metadata, and SVG graphs",
    )
    args = parser.parse_args(argv)
    paths = run_benchmarks(args.iterations, args.output_dir)
    print(f"Completed {args.iterations} measured iterations for each of k=2, k=3, and k=4.")
    for path in paths:
        print(path)


if __name__ == "__main__":
    main()
