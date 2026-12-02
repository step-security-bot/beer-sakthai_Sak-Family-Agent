"""Run tool-calling benchmarks against a local Hugging Face Transformers model."""

from __future__ import annotations

import argparse
import json
from collections import Counter
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import yaml

KNOWN_CATEGORIES = {
    "simple", "parallel", "held_out", "irrelevance_tools", "irrelevance_no_tools",
    "multi_turn", "irrelevance",
}


def parse_tool_calls(text: str) -> list[dict[str, Any]]:
    """Extract tool-call JSON from ChatML/XML wrappers and common function-call forms."""
    calls: list[dict[str, Any]] = []
    decoder = json.JSONDecoder()
    index = 0
    while index < len(text):
        if text[index] != "{":
            index += 1
            continue
        try:
            obj, end = decoder.raw_decode(text[index:])
        except json.JSONDecodeError:
            index += 1
            continue
        index += end
        if not isinstance(obj, dict):
            continue
        if isinstance(obj.get("name"), str):
            args = obj.get("arguments", {})
            if isinstance(args, str):
                try:
                    args = json.loads(args)
                except json.JSONDecodeError:
                    continue
            if isinstance(args, dict):
                calls.append({"name": obj["name"], "arguments": args})
        function = obj.get("function")
        if isinstance(function, dict) and isinstance(function.get("name"), str):
            args = function.get("arguments", {})
            if isinstance(args, str):
                try:
                    args = json.loads(args)
                except json.JSONDecodeError:
                    continue
            if isinstance(args, dict):
                calls.append({"name": function["name"], "arguments": args})
    return calls


def validate_arguments(arguments: dict[str, Any], schema: dict[str, Any]) -> bool:
    properties = schema.get("properties", {}) if isinstance(schema, dict) else {}
    required = schema.get("required", []) if isinstance(schema, dict) else []
    if not isinstance(properties, dict) or not isinstance(required, list):
        return False
    if any(key not in arguments for key in required):
        return False
    for key, value in arguments.items():
        prop = properties.get(key)
        if prop is None:
            if schema.get("additionalProperties", True) is False:
                return False
            continue
        kind = prop.get("type") if isinstance(prop, dict) else None
        if kind == "string" and not isinstance(value, str):
            return False
        if kind == "boolean" and not isinstance(value, bool):
            return False
        if kind == "integer" and (not isinstance(value, int) or isinstance(value, bool)):
            return False
        if kind == "number" and (not isinstance(value, (int, float)) or isinstance(value, bool)):
            return False
        if kind == "object" and not isinstance(value, dict):
            return False
        if kind == "array" and not isinstance(value, list):
            return False
        if "enum" in prop and value not in prop["enum"]:
            return False
    return True


def score_details(predicted: str, expected: list[dict] | list[str], tools: list[dict] | None = None) -> dict[str, Any]:
    calls = parse_tool_calls(predicted)
    expected_names = [item if isinstance(item, str) else item["name"] for item in expected]
    got_names = [call["name"] for call in calls]
    selection = Counter(got_names) == Counter(expected_names)
    expected_by_name = {item if isinstance(item, str) else item["name"]: item for item in expected}
    schemas = {}
    for tool in tools or []:
        if isinstance(tool.get("function"), dict):
            function = tool["function"]
            schemas[function.get("name")] = function.get("parameters", {})
        else:
            schemas[tool.get("name")] = tool.get("parameters", {})
    arguments_correct = selection
    schema_valid = selection
    call_by_name = {call["name"]: call["arguments"] for call in calls}
    for name, item in expected_by_name.items():
        args = call_by_name.get(name, {})
        if isinstance(item, dict) and any(args.get(key) != value for key, value in item.get("arguments", {}).items()):
            arguments_correct = False
        if name in schemas and not validate_arguments(args, schemas[name]):
            schema_valid = False
    strict = selection and arguments_correct and schema_valid
    return {
        "selection": selection,
        "arguments": arguments_correct,
        "schema_valid": schema_valid,
        "strict": strict,
        "predicted_tools": got_names,
        "parse_success": bool(calls) or not expected,
    }


def score_sample(predicted: str, expected: list[dict] | list[str]) -> tuple[bool, bool]:
    """Compatibility helper returning tool selection and expected-argument matches."""
    result = score_details(predicted, expected)
    return result["selection"], result["arguments"]


def _pct(ok: int, total: int) -> float:
    return round(ok / total * 100, 2) if total else 0.0


def aggregate(results: list[dict]) -> dict:
    categories: dict[str, list[dict]] = {}
    unknown = 0
    for row in results:
        category = row["category"]
        if category not in KNOWN_CATEGORIES:
            unknown += 1
            continue
        categories.setdefault(category, []).append(row)
    total_rows = [row for values in categories.values() for row in values]

    def metrics(rows: list[dict]) -> dict[str, Any]:
        n = len(rows)
        return {
            "count": n,
            "selection": _pct(sum(bool(row.get("selection")) for row in rows), n),
            "arguments": _pct(sum(bool(row.get("arguments")) for row in rows), n),
            "schema_valid": _pct(sum(bool(row.get("schema_valid", True)) for row in rows), n),
            "strict": _pct(sum(bool(row.get("strict", row.get("selection") and row.get("arguments"))) for row in rows), n),
            "parse_success": _pct(sum(bool(row.get("parse_success", True)) for row in rows), n),
        }

    return {
        "overall": metrics(total_rows),
        "categories": {category: metrics(rows) for category, rows in sorted(categories.items())},
        "unknown_count": unknown,
    }


def render_yaml(aggregate: dict, model: str, benchmark: str, run_id: str, status: str, summary: str) -> str:
    doc = {
        "backend": "run_bench",
        "benchmark_id": f"hf-benchmark-run-{run_id}",
        "completed_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "model": model,
        "benchmark": benchmark,
        "run_id": run_id,
        "status": status,
        "scores": aggregate,
        "summary": summary,
    }
    return yaml.safe_dump(doc, sort_keys=False)


def run_bench(rows: list[dict], predict: Callable[[list[dict], list[dict]], str]) -> list[dict]:
    results = []
    for row in rows:
        predicted = predict(row.get("messages", []), row.get("tools", []))
        expected = row.get("expected_tools", row.get("expected", []))
        score = score_details(predicted, expected, row.get("tools", []))
        results.append({"category": row.get("category", "unknown"), **score})
    return results


class TransformersPredictor:
    """Lazy local model loader; requires `torch` and `transformers` installed."""

    def __init__(
        self,
        model_id: str,
        *,
        device: str = "auto",
        max_new_tokens: int = 256,
        trust_remote_code: bool = False,
        revision: str | None = None,
    ):
        self.model_id = model_id
        self.revision = revision
        self.device = device
        self.max_new_tokens = max_new_tokens
        self.trust_remote_code = trust_remote_code
        self.tokenizer = None
        self.model = None

    def _load(self) -> None:
        if self.model is not None:
            return
        try:
            import torch
            from transformers import AutoModelForCausalLM, AutoTokenizer
        except ImportError as exc:
            raise RuntimeError("Install torch and transformers to run local model inference") from exc
        revision = self.revision
        self.tokenizer = AutoTokenizer.from_pretrained(
            self.model_id, revision=revision, trust_remote_code=self.trust_remote_code
        )
        kwargs: dict[str, Any] = {"trust_remote_code": self.trust_remote_code}
        if self.device == "auto":
            kwargs["device_map"] = "auto"
        self.model = AutoModelForCausalLM.from_pretrained(
            self.model_id, revision=revision, **kwargs
        )
        if self.device != "auto":
            self.model.to(self.device)
        self.model.eval()
        self._torch = torch

    def __call__(self, messages: list[dict], tools: list[dict]) -> str:
        self._load()
        assert self.tokenizer is not None and self.model is not None
        try:
            prompt = self.tokenizer.apply_chat_template(
                messages, tools=tools or None, tokenize=False, add_generation_prompt=True
            )
        except TypeError:
            prompt = self.tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
        inputs = self.tokenizer(prompt, return_tensors="pt")
        device = next(self.model.parameters()).device
        inputs = {key: value.to(device) for key, value in inputs.items()}
        with self._torch.inference_mode():
            output = self.model.generate(**inputs, max_new_tokens=self.max_new_tokens, do_sample=False)
        generated = output[0, inputs["input_ids"].shape[-1]:]
        return self.tokenizer.decode(generated, skip_special_tokens=False)


def _load_rows(path: Path) -> list[dict]:
    rows = []
    for line_no, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if line.strip():
            try:
                value = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"{path}:{line_no}: invalid JSON") from exc
            if not isinstance(value, dict):
                raise ValueError(f"{path}:{line_no}: row must be an object")
            rows.append(value)
    return rows


def main() -> None:
    parser = argparse.ArgumentParser(description="Run a local Transformers tool-calling benchmark")
    parser.add_argument("--dataset", type=Path, required=True, help="Benchmark JSONL with expected_tools labels")
    parser.add_argument("--model", required=True, help="Hugging Face model ID or local model directory")
    parser.add_argument("--device", default="auto", help="auto, cpu, cuda, or a torch device")
    parser.add_argument("--max-new-tokens", type=int, default=256)
    parser.add_argument("--trust-remote-code", action="store_true")
    parser.add_argument(
        "--revision",
        default=None,
        help="Hub commit SHA to pin the model to (recommended for reproducible runs)",
    )
    parser.add_argument("--smoke", type=int, default=0, help="Limit to N rows; 0 runs all rows")
    parser.add_argument("--out", type=Path, default=Path("benchmark-result.yaml"))
    parser.add_argument("--run-id", default=datetime.now(UTC).strftime("%Y%m%d_%H%M%S"))
    args = parser.parse_args()
    if args.smoke < 0 or args.max_new_tokens < 1:
        parser.error("--smoke must be nonnegative and --max-new-tokens must be positive")
    rows = _load_rows(args.dataset)
    if args.smoke:
        rows = rows[:args.smoke]
    if not rows:
        parser.error("benchmark dataset is empty")
    predictor = TransformersPredictor(
        args.model,
        device=args.device,
        max_new_tokens=args.max_new_tokens,
        trust_remote_code=args.trust_remote_code,
        revision=args.revision,
    )
    results = run_bench(rows, predictor)
    scores = aggregate(results)
    text = render_yaml(scores, args.model, args.dataset.stem, args.run_id,
        "completed", f"{len(results)} samples")
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
