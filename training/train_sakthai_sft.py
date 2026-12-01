"""Train SakThai SFT from explicit local split files; no implicit smoke run or Hub push."""

from __future__ import annotations

import argparse
from pathlib import Path

from datasets import load_dataset
from trl import SFTConfig, SFTTrainer

BASE_MODEL = "Qwen/Qwen2.5-0.5B-Instruct"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--train", type=Path, required=True, help="Training JSONL split")
    parser.add_argument("--validation", type=Path, required=True, help="Validation JSONL split")
    parser.add_argument("--model", default=BASE_MODEL, help="Base model or an intentional continued-training checkpoint")
    parser.add_argument("--output-dir", type=Path, default=Path("sakthai-sft-output"))
    parser.add_argument("--epochs", type=float, default=3)
    parser.add_argument("--max-length", type=int, default=512)
    parser.add_argument("--batch-size", type=int, default=1)
    parser.add_argument("--gradient-accumulation", type=int, default=8)
    parser.add_argument("--learning-rate", type=float, default=1e-4)
    parser.add_argument("--max-steps", type=int, default=-1, help="Use a small positive value only for smoke tests")
    parser.add_argument("--push-to-hub", action="store_true")
    parser.add_argument("--hub-model-id", help="Required with --push-to-hub")
    parser.add_argument("--cpu", action="store_true", help="Explicitly opt into CPU training")
    args = parser.parse_args()
    if args.push_to_hub and not args.hub_model_id:
        parser.error("--hub-model-id is required with --push-to-hub")
    if not args.train.is_file() or not args.validation.is_file():
        parser.error("both --train and --validation must point to existing JSONL files")

    train_dataset = load_dataset(  # nosec B615 - local JSONL file, not a Hub download
        "json", data_files=str(args.train), split="train"
    )
    validation_dataset = load_dataset(  # nosec B615 - local JSONL file, not a Hub download
        "json", data_files=str(args.validation), split="train"
    )
    trainer = SFTTrainer(
        model=args.model,
        args=SFTConfig(
            output_dir=str(args.output_dir),
            per_device_train_batch_size=args.batch_size,
            per_device_eval_batch_size=1,
            gradient_accumulation_steps=args.gradient_accumulation,
            learning_rate=args.learning_rate,
            num_train_epochs=args.epochs,
            max_steps=args.max_steps,
            logging_steps=10,
            eval_strategy="epoch",
            save_strategy="epoch",
            load_best_model_at_end=True,
            metric_for_best_model="eval_loss",
            greater_is_better=False,
            max_length=args.max_length,
            packing=False,
            use_cpu=args.cpu,
            report_to="none",
        ),
        train_dataset=train_dataset,
        eval_dataset=validation_dataset,
    )
    trainer.train()
    trainer.save_model(str(args.output_dir / "final"))
    if args.push_to_hub:
        trainer.model.push_to_hub(args.hub_model_id)


if __name__ == "__main__":
    main()
