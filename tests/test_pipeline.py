"""Tests for SakThai Pipeline."""

from typing import Any

from evaluation_tasks.sakthai_eval.benchmarks import (
    CONTEXT_BENCHMARK_DATASET,
    TOOL_BENCHMARK_DATASET,
)
from evaluation_tasks.sakthai_eval.train_eval_pipeline import (
    MATH_REASONING_DATASET,
    run_pipeline,
)


def _answer_lookup(datasets: tuple[list[dict[str, Any]], ...]) -> dict[str, str]:
    return {sample["prompt"]: sample["expected"] for dataset in datasets for sample in dataset}


def test_muffin_answer_is_six() -> None:
    assert MATH_REASONING_DATASET[0]["expected"] == "6"


def test_run_pipeline(tmp_path) -> None:
    answers = _answer_lookup(
        (TOOL_BENCHMARK_DATASET, CONTEXT_BENCHMARK_DATASET, MATH_REASONING_DATASET)
    )
    math_prompt = MATH_REASONING_DATASET[0]["prompt"]

    def correct_predictor(prompt: str) -> str:
        answer = answers[prompt]
        if prompt == math_prompt:
            return f"Working through it. </scratchpad>\nFinal answer: {answer}"
        return answer

    report = run_pipeline(
        tmp_path / "evaluation_report.json",
        predictors={
            "Nanthasit/sakthai-context-0.5b-merged-v3": correct_predictor,
            "Nanthasit/sakthai-context-0.5b-tools-sft-v3": lambda _: "incorrect",
        },
    )
    assert "Nanthasit/sakthai-context-0.5b-merged-v3" in report
    assert "Nanthasit/sakthai-context-0.5b-tools-sft-v3" in report
    assert report["Nanthasit/sakthai-context-0.5b-tools-sft-v3"]["tool_eval"]["accuracy"] == 0.0
    assert report["Nanthasit/sakthai-context-0.5b-merged-v3"]["math_eval"]["accuracy"] == 1.0
