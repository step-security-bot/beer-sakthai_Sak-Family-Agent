import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.dataset_prep.split_dataset import row_fingerprint, split_rows, write_splits  # noqa: E402


def row(text: str, category: str = "simple") -> dict:
    return {
        "messages": [{"role": "user", "content": text}],
        "tools": [{"name": "lookup", "parameters": {"type": "object"}}],
        "category": category,
    }


def test_split_is_reproducible_disjoint_and_deduplicated():
    rows = [row(f"item {index}", "parallel" if index % 2 else "simple") for index in range(100)]
    rows.append(dict(rows[0]))
    first, report = split_rows(rows, seed=7)
    second, _ = split_rows(rows, seed=7)
    fingerprints = {
        key: {row_fingerprint(item) for item in values} for key, values in first.items()
    }
    assert first == second
    assert not fingerprints["train"] & fingerprints["validation"]
    assert not fingerprints["train"] & fingerprints["test"]
    assert report["duplicates_removed"] == 1
    assert report["counts"]["validation"] > 0
    assert report["counts"]["test"] > 0


def test_protected_benchmark_examples_never_enter_any_split():
    protected = [row("secret benchmark case")]
    splits, report = split_rows([row("train case"), *protected], protected_rows=protected)
    assert all(
        row_fingerprint(item) != row_fingerprint(protected[0])
        for values in splits.values()
        for item in values
    )
    assert report["protected_overlap_removed"] == 1


def test_split_ratios_must_leave_training_rows():
    with pytest.raises(ValueError, match="sum to less than 1"):
        split_rows([row("x")], validation_ratio=0.5, test_ratio=0.5)


def test_write_splits_emits_files_and_report(tmp_path: Path):
    source = tmp_path / "input.jsonl"
    source.write_text("\n".join(json.dumps(row(f"text {index}")) for index in range(30)))
    rows = [json.loads(line) for line in source.read_text().splitlines()]
    result = write_splits(rows, tmp_path / "splits", seed=11)
    assert (
        result["counts"]["train"] + result["counts"]["validation"] + result["counts"]["test"] == 30
    )
    assert (tmp_path / "splits" / "train.jsonl").is_file()
    assert json.loads((tmp_path / "splits" / "split_report.json").read_text())["seed"] == 11
