import csv
import json
from xml.etree import ElementTree

import pytest

from simplified_mayo.benchmark import run_benchmarks


def test_benchmark_writes_raw_summary_metadata_and_graphs(tmp_path) -> None:
    paths = run_benchmarks(iterations=1, output_dir=tmp_path)
    assert len(paths) == 5
    raw_path, summary_path, environment_path, timing_path, size_path = paths

    with raw_path.open(newline="", encoding="utf-8") as raw_file:
        rows = list(csv.DictReader(raw_file))
    assert len(rows) == 3
    assert {row["k"] for row in rows} == {"2", "3", "4"}
    assert all(float(row["sign_ms"]) > 0 for row in rows)
    assert {row["signature_bytes"] for row in rows} == {"34", "40", "46"}
    assert {row["public_key_packed_payload_bytes"] for row in rows} == {"234"}
    assert {row["secret_key_packed_payload_bytes"] for row in rows} == {"250"}

    with summary_path.open(newline="", encoding="utf-8") as summary_file:
        summaries = list(csv.DictReader(summary_file))
    assert [row["k"] for row in summaries] == ["2", "3", "4"]
    assert all(row["iterations"] == "1" for row in summaries)

    metadata = json.loads(environment_path.read_text(encoding="utf-8"))
    assert metadata["k_values"] == [2, 3, 4]
    assert metadata["warmup_iterations_per_configuration"] == 1
    timing_svg = ElementTree.parse(timing_path).getroot()
    size_svg = ElementTree.parse(size_path).getroot()
    assert timing_svg.tag.endswith("svg")
    assert size_svg.tag.endswith("svg")


@pytest.mark.parametrize("iterations", [0, -1, True, 1.5])
def test_benchmark_rejects_invalid_iteration_count(tmp_path, iterations) -> None:
    with pytest.raises(ValueError):
        run_benchmarks(iterations=iterations, output_dir=tmp_path)
