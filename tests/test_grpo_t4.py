from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from training.train_grpo_t4 import (  # noqa: E402
    DEFAULT_MODEL,
    exact_answer_reward,
    extract_expected_answer,
    format_soft_reward,
    format_strict_reward,
    prepare_gsm8k,
    reasoning_quality_reward,
    validate_batch,
)


def test_extract_gsm8k_answer_uses_final_delimiter():
    assert extract_expected_answer("work #### 12,345") == "12345"
    assert extract_expected_answer("no delimiter") is None


def test_format_rewards_distinguish_format_and_reasoning():
    valid = "<reasoning>First compute 2 + 2. Then report the result.</reasoning><answer>4</answer>"
    invalid = "<reasoning>short</reasoning><answer>4</answer> trailing"
    assert format_soft_reward([valid, invalid]) == [0.8, 0.8]
    assert format_strict_reward([valid, invalid]) == [1.0, 0.0]
    assert reasoning_quality_reward([valid, invalid]) == [0.25, -0.25]


def test_exact_answer_reward_requires_tags_and_exact_verification():
    completions = [
        "<reasoning>calculate</reasoning><answer>1,234</answer>",
        "<reasoning>calculate</reasoning><answer>1235</answer>",
        "answer is 1234",
    ]
    assert exact_answer_reward(completions, answer=["1234", "1234", "1234"]) == [3.0, -0.5, -0.5]


def test_batch_math_has_more_than_two_unique_prompts():
    assert validate_batch(3, 4, 4) == 12
    with pytest.raises(ValueError, match="divisible"):
        validate_batch(1, 3, 4)
    with pytest.raises(ValueError, match="more than 2"):
        validate_batch(2, 4, 4)


def test_default_model_is_small_for_t4_smoke():
    assert "1.7B" in DEFAULT_MODEL


def test_gsm8k_preparation_fails_cleanly_without_datasets(monkeypatch):
    import builtins

    original_import = builtins.__import__

    def blocked(name, *args, **kwargs):
        if name == "datasets":
            raise ImportError("missing optional package")
        return original_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", blocked)
    with pytest.raises(RuntimeError, match="Install datasets"):
        prepare_gsm8k(limit=1)
