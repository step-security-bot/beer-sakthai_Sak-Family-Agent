"""Tests for SakThai Benchmarks."""

from typing import Any

from evaluation_tasks.sakthai_eval.benchmarks import (
    CONTEXT_BENCHMARK_DATASET,
    TOOL_BENCHMARK_DATASET,
)
from evaluation_tasks.sakthai_eval.eval_harness import SakThaiEvalHarness


def _answer_lookup(dataset: list[dict[str, Any]]) -> dict[str, str]:
    return {sample["prompt"]: sample["expected"] for sample in dataset}


def test_tool_benchmarks() -> None:
    answers = _answer_lookup(TOOL_BENCHMARK_DATASET)
    harness = SakThaiEvalHarness(
        "Nanthasit/sakthai-context-0.5b-tools-sft-v3",
        predictor=lambda prompt: answers[prompt],
    )
    report = harness.run_evaluation(TOOL_BENCHMARK_DATASET)
    assert report["total"] == len(TOOL_BENCHMARK_DATASET)
    assert report["accuracy"] == 1.0


def test_context_benchmarks() -> None:
    answers = _answer_lookup(CONTEXT_BENCHMARK_DATASET)
    harness = SakThaiEvalHarness(
        "Nanthasit/sakthai-context-0.5b-merged-v3",
        predictor=lambda prompt: answers[prompt],
    )
    report = harness.run_evaluation(CONTEXT_BENCHMARK_DATASET)
    assert report["total"] == len(CONTEXT_BENCHMARK_DATASET)
    assert report["accuracy"] == 1.0
