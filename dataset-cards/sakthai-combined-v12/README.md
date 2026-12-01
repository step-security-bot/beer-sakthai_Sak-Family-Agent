---
license: apache-2.0
language:
  - en
task_categories:
  - text-generation
size_categories:
  - 1K<n<10K
pretty_name: SakThai Combined v12 — Tool-Calling Training Dataset
---

# SakThai Combined v12

Tool-calling and multi-turn SFT corpus used by the SakThai model family. Upstream source: [Nanthasit/sakthai-combined-v12](https://huggingface.co/datasets/Nanthasit/sakthai-combined-v12).

## Dataset contents

The upstream dataset contains 7,437 rows with `messages` and `tools` fields. Its upstream Hub revision used for this local copy is `a3c6d93704489d13c25a9d8b0acfc2086c889d3c`.

## Local reproducible splits

These split files were generated locally from the pinned upstream JSONL, after duplicate removal and exact-content exclusion against [sakthai-bench-v3](https://huggingface.co/datasets/Nanthasit/sakthai-bench-v3).

| File | Rows | Purpose |
|---|---:|---|
| `data/training/sakthai-v12/splits/train.jsonl` | 6,067 | SFT training |
| `data/training/sakthai-v12/splits/validation.jsonl` | 336 | Validation and checkpoint selection |
| `data/training/sakthai-v12/splits/test.jsonl` | 336 | Held-out local test |

Split configuration: seed `42`, 90/5/5 target ratios, canonical JSON SHA-256 deduplication, and exact benchmark-row exclusion. The run removed 698 duplicate rows and found no exact matches with the 449 benchmark rows. The original v12 source contains no category column, so the generated split is not category-stratified.

Detailed counts and settings are in `data/training/sakthai-v12/splits/split_report.json`. The original download is `data/training/sakthai-v12/v12.jsonl`; benchmark source is `data/benchmarks/sakthai-bench-v3.jsonl`.

## Publishing status

These generated split artifacts and this card are **local only**. They have not been uploaded to Hugging Face. The upstream v12 repository remains unchanged.

To load the original upstream dataset:

```python
from datasets import load_dataset

dataset = load_dataset("Nanthasit/sakthai-combined-v12", split="train")
```

To create the local splits again from the downloaded files:

```bash
python scripts/dataset_prep/split_dataset.py \
  --input data/training/sakthai-v12/v12.jsonl \
  --out-dir data/training/sakthai-v12/splits \
  --protected data/benchmarks/sakthai-bench-v3.jsonl \
  --seed 42 --validation-ratio 0.05 --test-ratio 0.05
```
