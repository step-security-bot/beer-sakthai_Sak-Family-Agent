"""Run optional Unsloth GRPO on GSM8K with deterministic Python verifiers.

This script is intended for an attached CUDA GPU. It does not publish anything
unless --push-to-hub is explicitly supplied and HF_TOKEN is present.
"""

from __future__ import annotations

import argparse
import os
import re
from pathlib import Path
from typing import Any

DEFAULT_MODEL = "unsloth/Qwen3-1.7B-unsloth-bnb-4bit"
SYSTEM_PROMPT = """Solve the problem, then return exactly this structure:
<reasoning>brief, task-relevant explanation</reasoning>
<answer>final answer only</answer>"""
FORMAT_RE = re.compile(
    r"^\s*<reasoning>\s*(.*?)\s*</reasoning>\s*<answer>\s*(.*?)\s*</answer>\s*$",
    re.DOTALL,
)
ANSWER_RE = re.compile(r"<answer>\s*(.*?)\s*</answer>", re.DOTALL)
NUMBER_RE = re.compile(r"-?\d[\d,]*(?:\.\d+)?")
# Pin the Hub dataset to an immutable commit (Bandit B615).
GSM8K_REVISION = "740312add88f781978c0658806c59bc2815b9866"


def completion_text(completion: Any) -> str:
    if isinstance(completion, str):
        return completion
    if isinstance(completion, list) and completion:
        first = completion[0]
        if isinstance(first, dict):
            return str(first.get("content", ""))
        return str(first)
    if isinstance(completion, dict):
        return str(completion.get("content", ""))
    return ""


def extract_expected_answer(text: str) -> str | None:
    if "####" not in text:
        return None
    return text.rsplit("####", maxsplit=1)[1].strip().replace(",", "")


def normalize_answer(text: str) -> str:
    value = text.strip().replace(",", "").replace("$", "").replace("%", "")
    return value.rstrip(".").strip()


def extract_numeric_answer(text: str) -> str | None:
    match = ANSWER_RE.search(text)
    if not match:
        return None
    matches = NUMBER_RE.findall(match.group(1))
    return matches[-1].replace(",", "") if matches else None


def format_soft_reward(completions: list[Any], **kwargs: Any) -> list[float]:
    """Small shaping reward for a single occurrence of each expected XML tag."""
    rewards = []
    for completion in completions:
        text = completion_text(completion)
        score = 0.0
        for tag in ("<reasoning>", "</reasoning>", "<answer>", "</answer>"):
            count = text.count(tag)
            score += 0.2 if count == 1 else -0.1 if count > 1 else 0.0
        rewards.append(score)
    return rewards


def format_strict_reward(completions: list[Any], **kwargs: Any) -> list[float]:
    """Reward only the exact reasoning-then-answer format, with no trailing text."""
    return [1.0 if FORMAT_RE.fullmatch(completion_text(item)) else 0.0 for item in completions]


def reasoning_quality_reward(completions: list[Any], **kwargs: Any) -> list[float]:
    """Lightly reward concise non-empty reasoning; penalize empty/repetitive filler."""
    scores = []
    for completion in completions:
        match = FORMAT_RE.fullmatch(completion_text(completion))
        if not match:
            scores.append(-0.25)
            continue
        reasoning = match.group(1).strip()
        words = reasoning.split()
        if len(words) < 5:
            scores.append(-0.25)
        elif len(set(word.lower() for word in words)) / len(words) < 0.35:
            scores.append(-0.5)
        else:
            scores.append(0.25)
    return scores


def exact_answer_reward(
    completions: list[Any], answer: list[str] | None = None, **kwargs: Any
) -> list[float]:
    """Verifiable answer reward; no approximate numeric credit is granted."""
    if answer is None or len(answer) != len(completions):
        raise ValueError("answer labels must be provided for every completion")
    scores = []
    for completion, expected in zip(completions, answer, strict=True):
        predicted = extract_numeric_answer(completion_text(completion))
        scores.append(3.0 if predicted and normalize_answer(predicted) == normalize_answer(str(expected)) else -0.5)
    return scores


def prepare_gsm8k(limit: int | None = None):
    """Load GSM8K and map it to TRL's conversational prompt-only format + answer label."""
    try:
        from datasets import load_dataset
    except ImportError as exc:
        raise RuntimeError("Install datasets in the GPU notebook environment first") from exc
    dataset = load_dataset(
        "openai/gsm8k", "main", split="train", revision=GSM8K_REVISION
    )
    if limit is not None:
        dataset = dataset.select(range(min(limit, len(dataset))))

    def prepare(row: dict[str, Any]) -> dict[str, Any]:
        answer = extract_expected_answer(row["answer"])
        if answer is None:
            raise ValueError("GSM8K row is missing the #### ground-truth answer delimiter")
        return {
            "prompt": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": row["question"]},
            ],
            "answer": answer,
        }

    return dataset.map(prepare, remove_columns=dataset.column_names)


def validate_batch(batch_size: int, gradient_accumulation: int, generations: int) -> int:
    """Check single-GPU GRPO divisibility and Unsloth's >2 prompt-group minimum."""
    if min(batch_size, gradient_accumulation, generations) < 1:
        raise ValueError("batch, accumulation, and generations must be positive")
    effective_batch = batch_size * gradient_accumulation
    if effective_batch % generations:
        raise ValueError("batch_size * gradient_accumulation must be divisible by num_generations")
    if effective_batch // generations <= 2:
        raise ValueError("effective batch must contain more than 2 unique prompts per generation cycle")
    return effective_batch


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", default=DEFAULT_MODEL)
    parser.add_argument("--output-dir", type=Path, default=Path("grpo_outputs"))
    parser.add_argument("--max-steps", type=int, default=20, help="Start small; increase only after eval")
    parser.add_argument("--dataset-limit", type=int, default=64, help="Small smoke-sized GSM8K subset by default")
    parser.add_argument("--batch-size", type=int, default=3)
    parser.add_argument("--gradient-accumulation", type=int, default=4)
    parser.add_argument("--num-generations", type=int, default=4)
    parser.add_argument("--max-prompt-length", type=int, default=256)
    parser.add_argument("--max-completion-length", type=int, default=384)
    parser.add_argument("--vllm-memory-utilization", type=float, default=0.50)
    parser.add_argument("--push-to-hub", action="store_true")
    parser.add_argument("--hub-repo-id", help="Target adapter repo, e.g. Nanthasit/sakthai-grpo-r0")
    parser.add_argument("--export-gguf", action="store_true", help="Export only after training and optional adapter upload")
    parser.add_argument("--gguf-repo-id", help="Target GGUF repo; requires --export-gguf")
    parser.add_argument("--private", action="store_true", help="Create private Hub artifacts")
    return parser


def main() -> None:
    args = build_parser().parse_args()
    validate_batch(args.batch_size, args.gradient_accumulation, args.num_generations)
    if args.max_steps < 1 or args.dataset_limit < 1:
        raise SystemExit("--max-steps and --dataset-limit must be positive")
    if not 0.1 <= args.vllm_memory_utilization <= 0.95:
        raise SystemExit("--vllm-memory-utilization must be in [0.1, 0.95]")
    if args.push_to_hub and not args.hub_repo_id:
        raise SystemExit("--hub-repo-id is required with --push-to-hub")
    if args.export_gguf and not args.gguf_repo_id:
        raise SystemExit("--gguf-repo-id is required with --export-gguf")
    if (args.push_to_hub or args.export_gguf) and not os.environ.get("HF_TOKEN"):
        raise SystemExit("Set HF_TOKEN in notebook secrets before uploading artifacts")

    os.environ.setdefault("UNSLOTH_VLLM_STANDBY", "1")
    os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")
    try:
        import importlib

        unsloth = importlib.import_module("unsloth")
        FastLanguageModel = unsloth.FastLanguageModel
        import torch
        from trl import GRPOConfig, GRPOTrainer
    except ImportError as exc:
        raise SystemExit(
            "Run this script in a GPU notebook after installing compatible Unsloth, TRL, vLLM and datasets"
        ) from exc
    if not torch.cuda.is_available():
        raise SystemExit("CUDA GPU required; choose a GPU runtime before training")

    dataset = prepare_gsm8k(args.dataset_limit)
    model, tokenizer = FastLanguageModel.from_pretrained(
        model_name=args.model,
        max_seq_length=args.max_prompt_length + args.max_completion_length,
        load_in_4bit=True,
        fast_inference=True,
        max_lora_rank=16,
        gpu_memory_utilization=args.vllm_memory_utilization,
    )
    model = FastLanguageModel.get_peft_model(
        model,
        r=16,
        lora_alpha=32,
        lora_dropout=0,
        target_modules=["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"],
        use_gradient_checkpointing="unsloth",
        random_state=3407,
    )
    config = GRPOConfig(
        output_dir=str(args.output_dir),
        learning_rate=5e-6,
        per_device_train_batch_size=args.batch_size,
        gradient_accumulation_steps=args.gradient_accumulation,
        steps_per_generation=args.gradient_accumulation,
        num_generations=args.num_generations,
        max_prompt_length=args.max_prompt_length,
        max_completion_length=args.max_completion_length,
        max_steps=args.max_steps,
        beta=0.0,
        loss_type="dr_grpo",
        mask_truncated_completions=True,
        temperature=1.0,
        use_vllm=True,
        vllm_mode="colocate",
        vllm_gpu_memory_utilization=args.vllm_memory_utilization,
        logging_steps=1,
        save_strategy="steps",
        save_steps=max(1, args.max_steps // 4),
        save_total_limit=2,
        report_to="none",
        fp16=not torch.cuda.is_bf16_supported(),
        bf16=torch.cuda.is_bf16_supported(),
    )
    trainer = GRPOTrainer(
        model=model,
        processing_class=tokenizer,
        reward_funcs=[format_soft_reward, format_strict_reward, reasoning_quality_reward, exact_answer_reward],
        args=config,
        train_dataset=dataset,
    )
    trainer.train()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    model.save_lora(str(args.output_dir / "lora"))
    tokenizer.save_pretrained(str(args.output_dir / "tokenizer"))

    if args.push_to_hub:
        model.push_to_hub(args.hub_repo_id, token=os.environ["HF_TOKEN"], private=args.private)
        tokenizer.push_to_hub(args.hub_repo_id, token=os.environ["HF_TOKEN"], private=args.private)
    if args.export_gguf:
        model.push_to_hub_gguf(
            args.gguf_repo_id,
            tokenizer,
            quantization_method="q4_k_m",
            token=os.environ["HF_TOKEN"],
            private=args.private,
        )


if __name__ == "__main__":
    main()
