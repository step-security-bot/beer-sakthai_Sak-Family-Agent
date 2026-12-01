"""SakThai 0.5B Evaluation Harness.

The harness does not invent predictions. Callers supply a ``predictor`` that maps
a prompt to a model response, so accuracy always reflects real inference. Grading
is exact-match after whitespace stripping; substring matching is deliberately not
used because it accepts wrong answers such as ``"112"`` for the expected ``"12"``.
"""

from collections.abc import Callable
from typing import Any

Predictor = Callable[[str], str]


class SakThaiEvalHarness:
    def __init__(
        self,
        model_id: str,
        device: str = "cpu",
        predictor: Predictor | None = None,
    ) -> None:
        self.model_id = model_id
        self.device = device
        self._predictor = predictor

    def load_model(self) -> dict[str, Any]:
        """Report backend readiness without downloading or faking a model."""
        status = "ready" if self._predictor is not None else "unavailable"
        return {"model_id": self.model_id, "status": status, "device": self.device}

    def evaluate_sample(self, sample: dict[str, Any]) -> dict[str, Any]:
        if self._predictor is None:
            raise RuntimeError(
                "no predictor configured; pass predictor=<callable> to SakThaiEvalHarness"
            )
        prompt = sample.get("prompt", "")
        expected = str(sample.get("expected", "")).strip()
        prediction = self._predictor(prompt).strip()
        answer_prefix = sample.get("final_answer_prefix")
        graded_prediction = prediction
        if answer_prefix is not None:
            answer_prefix = str(answer_prefix)
            if answer_prefix in prediction:
                graded_prediction = prediction.rsplit(answer_prefix, maxsplit=1)[-1].strip()
            else:
                graded_prediction = ""
        return {
            "prompt": prompt,
            "expected": expected,
            "prediction": prediction,
            "success": graded_prediction == expected,
        }

    def run_evaluation(self, dataset: list[dict[str, Any]]) -> dict[str, Any]:
        results = [self.evaluate_sample(s) for s in dataset]
        successes = sum(1 for r in results if r["success"])
        accuracy = successes / len(results) if results else 0.0
        return {
            "model_id": self.model_id,
            "total": len(results),
            "successes": successes,
            "accuracy": accuracy,
            "results": results,
        }
