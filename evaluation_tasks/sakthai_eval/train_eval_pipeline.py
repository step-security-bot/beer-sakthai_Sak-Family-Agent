"""SakThai 0.5B Training and Evaluation Pipeline."""

import json
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from evaluation_tasks.sakthai_eval.benchmarks import (
    CONTEXT_BENCHMARK_DATASET,
    TOOL_BENCHMARK_DATASET,
)
from evaluation_tasks.sakthai_eval.eval_harness import Predictor, SakThaiEvalHarness

# 15 - 2 - 5 + 6 - 2 - 6 = 6
MATH_REASONING_DATASET: list[dict[str, Any]] = [
    {
        "prompt": (
            "If you start with 15 muffins, eat 2, give 5 away, buy 6, "
            "eat 2, and then eat 6 more, how many are left? Show reasoning in "
            "<scratchpad>...</scratchpad>, then put only the answer after "
            "Final answer:\n<scratchpad>"
        ),
        "expected": "6",
        "final_answer_prefix": "Final answer:",
    }
]


def run_pipeline(
    output_path: Path | None = None,
    predictors: Mapping[str, Predictor] | None = None,
) -> dict[str, Any]:
    models = [
        "Nanthasit/sakthai-context-0.5b-merged-v3",
        "Nanthasit/sakthai-context-0.5b-tools-sft-v3",
    ]

    reports = {}
    for model_id in models:
        predictor = predictors.get(model_id) if predictors is not None else None
        if predictor is None:
            raise RuntimeError(
                f"no predictor configured for {model_id}; pass predictors={{model_id: callable}}"
            )
        harness = SakThaiEvalHarness(model_id, predictor=predictor)
        tool_report = harness.run_evaluation(TOOL_BENCHMARK_DATASET)
        context_report = harness.run_evaluation(CONTEXT_BENCHMARK_DATASET)
        math_report = harness.run_evaluation(MATH_REASONING_DATASET)

        reports[model_id] = {
            "tool_eval": tool_report,
            "context_eval": context_report,
            "math_eval": math_report,
        }

    if output_path is None:
        output_path = Path(__file__).with_name("evaluation_report.json")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8") as f:
        json.dump(reports, f, indent=2)

    return reports


if __name__ == "__main__":
    try:
        rep = run_pipeline()
    except RuntimeError as exc:
        raise SystemExit(
            f"{exc}; call run_pipeline(predictors={{model_id: callable}}) from a model backend"
        ) from exc
    print("Pipeline evaluation complete:", json.dumps(rep, indent=2))
