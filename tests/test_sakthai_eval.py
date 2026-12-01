"""Tests for SakThai Eval Harness."""

import pytest

from evaluation_tasks.sakthai_eval.eval_harness import SakThaiEvalHarness


def test_harness_without_predictor_reports_unavailable() -> None:
    harness = SakThaiEvalHarness("Nanthasit/sakthai-context-0.5b-merged-v3")
    assert harness.load_model()["status"] == "unavailable"
    with pytest.raises(RuntimeError):
        harness.run_evaluation([{"prompt": "test prompt", "expected": "test prompt"}])


def test_run_evaluation_uses_the_supplied_predictor() -> None:
    harness = SakThaiEvalHarness(
        "Nanthasit/sakthai-context-0.5b-tools-sft-v3",
        predictor=lambda prompt: prompt.upper(),
    )
    assert harness.load_model()["status"] == "ready"
    report = harness.run_evaluation([{"prompt": "test prompt", "expected": "TEST PROMPT"}])
    assert report["total"] == 1
    assert report["successes"] == 1
    assert report["accuracy"] == 1.0


def test_grading_is_exact_match_not_substring() -> None:
    harness = SakThaiEvalHarness("model", predictor=lambda _: "112")
    report = harness.run_evaluation([{"prompt": "p", "expected": "12"}])
    assert report["successes"] == 0
    assert report["results"][0]["success"] is False


def test_final_answer_is_graded_after_scratchpad() -> None:
    harness = SakThaiEvalHarness(
        "model",
        predictor=lambda _: "Let me calculate. </scratchpad>\nFinal answer: 6",
    )
    report = harness.run_evaluation(
        [{"prompt": "p", "expected": "6", "final_answer_prefix": "Final answer:"}]
    )
    assert report["successes"] == 1
    assert report["results"][0]["prediction"].startswith("Let me calculate.")
