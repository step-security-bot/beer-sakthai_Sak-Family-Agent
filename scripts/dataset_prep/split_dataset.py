"""Create deterministic, deduplicated train/validation/test JSONL splits."""

from __future__ import annotations

import argparse
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any


def canonical_json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def row_fingerprint(row: dict[str, Any]) -> str:
    """Fingerprint conversational content and tool schemas, not source metadata."""
    payload = {key: row.get(key) for key in ("messages", "tools") if key in row}
    if not payload:
        payload = {key: value for key, value in row.items() if not key.startswith("_")}
    return hashlib.sha256(canonical_json(payload).encode("utf-8")).hexdigest()


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for line_number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except json.JSONDecodeError as exc:
            raise ValueError(f"{path}:{line_number}: invalid JSON") from exc
        if not isinstance(row, dict):
            raise ValueError(f"{path}:{line_number}: each row must be a JSON object")
        rows.append(row)
    return rows


def split_rows(
    rows: list[dict[str, Any]],
    *,
    seed: int = 42,
    validation_ratio: float = 0.05,
    test_ratio: float = 0.05,
    protected_rows: list[dict[str, Any]] | None = None,
) -> tuple[dict[str, list[dict[str, Any]]], dict[str, Any]]:
    if validation_ratio < 0 or test_ratio < 0 or validation_ratio + test_ratio >= 1:
        raise ValueError("validation_ratio and test_ratio must be nonnegative and sum to less than 1")

    protected = {row_fingerprint(row) for row in (protected_rows or [])}
    seen: set[str] = set()
    groups: dict[str, list[tuple[str, dict[str, Any]]]] = defaultdict(list)
    duplicates_removed = 0
    protected_removed = 0
    source_counts: Counter[str] = Counter()

    for row in rows:
        fingerprint = row_fingerprint(row)
        if fingerprint in protected:
            protected_removed += 1
            continue
        if fingerprint in seen:
            duplicates_removed += 1
            continue
        seen.add(fingerprint)
        category = str(row.get("category", row.get("_category", "source")))
        groups[category].append((fingerprint, row))
        source_counts[str(row.get("source", "unspecified"))] += 1

    splits: dict[str, list[dict[str, Any]]] = {"train": [], "validation": [], "test": []}
    for category, group in groups.items():
        group.sort(key=lambda item: hashlib.sha256(f"{seed}:{item[0]}".encode()).hexdigest())
        count = len(group)
        n_test = int(count * test_ratio)
        n_validation = int(count * validation_ratio)
        if test_ratio and count >= 3:
            n_test = max(n_test, 1)
        if validation_ratio and count >= 3:
            n_validation = max(n_validation, 1)
        while n_test + n_validation >= count and (n_test or n_validation):
            if n_test >= n_validation and n_test:
                n_test -= 1
            elif n_validation:
                n_validation -= 1
        for index, (_, row) in enumerate(group):
            target = "test" if index < n_test else "validation" if index < n_test + n_validation else "train"
            clean = {key: value for key, value in row.items() if key not in {"_category", "_source"}}
            clean.setdefault("category", category)
            splits[target].append(clean)

    for name in splits:
        splits[name].sort(key=lambda row: row_fingerprint(row))

    fingerprints = {name: {row_fingerprint(row) for row in values} for name, values in splits.items()}
    if fingerprints["train"] & fingerprints["validation"] or fingerprints["train"] & fingerprints["test"] or fingerprints["validation"] & fingerprints["test"]:
        raise RuntimeError("split leakage detected: duplicate content crossed split boundaries")
    if fingerprints["train"] & protected:
        raise RuntimeError("protected evaluation content leaked into training split")

    report = {
        "seed": seed,
        "ratios": {"train": 1 - validation_ratio - test_ratio, "validation": validation_ratio, "test": test_ratio},
        "counts": {name: len(values) for name, values in splits.items()},
        "categories": {name: dict(Counter(str(row.get("category", "source")) for row in values)) for name, values in splits.items()},
        "unique_sources": dict(source_counts),
        "duplicates_removed": duplicates_removed,
        "protected_overlap_removed": protected_removed,
        "protected_rows_count": len(protected),
    }
    return splits, report


def write_splits(
    rows: list[dict[str, Any]],
    output_dir: Path,
    *,
    seed: int = 42,
    validation_ratio: float = 0.05,
    test_ratio: float = 0.05,
    protected_path: Path | None = None,
) -> dict[str, Any]:
    protected_rows = load_jsonl(protected_path) if protected_path else []
    splits, report = split_rows(rows, seed=seed, validation_ratio=validation_ratio,
        test_ratio=test_ratio, protected_rows=protected_rows)
    output_dir.mkdir(parents=True, exist_ok=True)
    for name, values in splits.items():
        path = output_dir / f"{name}.jsonl"
        path.write_text("".join(canonical_json(row) + "\n" for row in values), encoding="utf-8")
    (output_dir / "split_report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True, help="JSONL corpus, not an evaluation benchmark")
    parser.add_argument("--out-dir", type=Path, required=True)
    parser.add_argument("--protected", type=Path, help="Optional benchmark JSONL to keep out of every split")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--validation-ratio", type=float, default=0.05)
    parser.add_argument("--test-ratio", type=float, default=0.05)
    args = parser.parse_args()
    report = write_splits(load_jsonl(args.input), args.out_dir, seed=args.seed,
        validation_ratio=args.validation_ratio, test_ratio=args.test_ratio,
        protected_path=args.protected)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
