"""Persistent checkpoint storage and partial step-resume helpers for team runs."""

from __future__ import annotations

import contextlib
import json
import logging
import os
import re
import tempfile
from pathlib import Path
from typing import Any

from ..config import redact_secrets
from .dag import downstream_step_names
from .engine import load_pipeline_from_dict
from .models import PipelineDefinition, RunCheckpoint
from .registry import get_pipeline_by_name

logger = logging.getLogger(__name__)

SAFE_RUN_ID_RE: re.Pattern[str] = re.compile(r"^teamrun-[a-f0-9]{8,16}$")
MAX_CHECKPOINT_STEP_CHARS: int = 32_000
MAX_RETAINED_RUNS: int = 100


def _sanitize_text(value: str) -> str:
    cleaned = redact_secrets(value)
    if len(cleaned) > MAX_CHECKPOINT_STEP_CHARS:
        return cleaned[:MAX_CHECKPOINT_STEP_CHARS] + "\n...[truncated]"
    return cleaned


def _sanitize_checkpoint(checkpoint: RunCheckpoint) -> RunCheckpoint:
    clean_context = {str(k): _sanitize_text(str(v)) for k, v in checkpoint.context.items()}
    clean_steps: list[dict[str, Any]] = []
    for item in checkpoint.steps:
        entry = dict(item)
        if "output" in entry and entry["output"] is not None:
            entry["output"] = _sanitize_text(str(entry["output"]))
        if "error" in entry and entry["error"] is not None:
            entry["error"] = _sanitize_text(str(entry["error"]))
        clean_steps.append(entry)

    return RunCheckpoint(
        run_id=checkpoint.run_id,
        pipeline_name=checkpoint.pipeline_name,
        task=_sanitize_text(checkpoint.task),
        dry_run=checkpoint.dry_run,
        resumed_from=checkpoint.resumed_from,
        status=checkpoint.status,
        started_at=checkpoint.started_at,
        updated_at=checkpoint.updated_at,
        total_duration_ms=checkpoint.total_duration_ms,
        total_tokens=checkpoint.total_tokens,
        context=clean_context,
        steps=clean_steps,
        pipeline_snapshot=dict(checkpoint.pipeline_snapshot),
    )


class CheckpointStore:
    """File-backed atomic JSON checkpoint store under ``<SAKTHAI_HOME>/team_runs/``."""

    def __init__(self, home: Path | str | None = None) -> None:
        self._home = home

    @property
    def runs_dir(self) -> Path:
        if self._home is not None:
            base = Path(self._home).expanduser().resolve()
        else:
            env_home = os.environ.get("SAKTHAI_HOME")
            base = (
                Path(env_home).expanduser().resolve()
                if env_home
                else (Path.home() / ".sakthai").resolve()
            )
        return base / "team_runs"

    def _safe_run_path(self, run_id: str) -> Path:
        clean = run_id.strip()
        if not SAFE_RUN_ID_RE.match(clean):
            raise ValueError(f"Invalid run_id '{run_id}'. Must match ^teamrun-[a-f0-9]{{8,16}}$.")
        root = self.runs_dir.resolve()
        target = (root / f"{clean}.json").resolve()
        if not target.is_relative_to(root):
            raise ValueError(f"Path traversal blocked for run_id '{run_id}'.")
        return target

    def save(self, checkpoint: RunCheckpoint) -> Path:
        """Sanitize, atomically persist a checkpoint, and enforce retention cap."""
        target = self._safe_run_path(checkpoint.run_id)
        sanitized = _sanitize_checkpoint(checkpoint)
        target.parent.mkdir(parents=True, exist_ok=True)

        payload = json.dumps(sanitized.to_dict(), indent=2, ensure_ascii=False)
        fd, tmp_name = tempfile.mkstemp(
            dir=str(target.parent), prefix=f".{sanitized.run_id}.", suffix=".tmp"
        )
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as fh:
                fh.write(payload)
                fh.write("\n")
            os.replace(tmp_name, target)
        except Exception:
            if os.path.exists(tmp_name):
                os.unlink(tmp_name)
            raise

        self._prune_old_runs()
        return target

    def load(self, run_id: str) -> RunCheckpoint:
        """Load a persisted checkpoint by run_id."""
        target = self._safe_run_path(run_id)
        if not target.is_file():
            raise FileNotFoundError(f"Run checkpoint '{run_id}' not found.")
        raw = json.loads(target.read_text(encoding="utf-8"))
        if not isinstance(raw, dict):
            raise ValueError(f"Corrupt run checkpoint '{run_id}'.")
        return RunCheckpoint.from_dict(raw)

    def list_runs(self, limit: int = 25) -> list[dict[str, Any]]:
        """List recent run summaries sorted newest-first."""
        root = self.runs_dir
        if not root.is_dir():
            return []

        summaries: list[dict[str, Any]] = []
        for path in root.iterdir():
            if not path.is_file() or path.suffix != ".json":
                continue
            if not SAFE_RUN_ID_RE.match(path.stem):
                continue
            try:
                raw = json.loads(path.read_text(encoding="utf-8"))
                if not isinstance(raw, dict):
                    continue
                steps = raw.get("steps") or []
                completed_count = sum(
                    1 for s in steps if isinstance(s, dict) and s.get("status") == "completed"
                )
                failed_count = sum(
                    1 for s in steps if isinstance(s, dict) and s.get("status") == "failed"
                )
                summaries.append(
                    {
                        "run_id": str(raw.get("run_id", path.stem)),
                        "pipeline_name": str(raw.get("pipeline_name", "")),
                        "task": str(raw.get("task", "")),
                        "dry_run": bool(raw.get("dry_run", False)),
                        "resumed_from": raw.get("resumed_from"),
                        "status": str(raw.get("status", "unknown")),
                        "started_at": str(raw.get("started_at", "")),
                        "updated_at": str(raw.get("updated_at", "")),
                        "total_duration_ms": float(raw.get("total_duration_ms", 0.0)),
                        "total_tokens": int(raw.get("total_tokens", 0)),
                        "steps_total": len(steps),
                        "steps_completed": completed_count,
                        "steps_failed": failed_count,
                    }
                )
            except Exception as exc:  # noqa: BLE001
                logger.debug("Skipping unreadable checkpoint %s: %s", path, exc)

        summaries.sort(key=lambda item: (item["updated_at"], item["run_id"]), reverse=True)
        capped = max(1, min(limit, MAX_RETAINED_RUNS))
        return summaries[:capped]

    def _prune_old_runs(self) -> None:
        root = self.runs_dir
        if not root.is_dir():
            return

        candidate_paths = [
            path
            for path in root.iterdir()
            if path.is_file() and path.suffix == ".json" and SAFE_RUN_ID_RE.match(path.stem)
        ]
        if len(candidate_paths) <= MAX_RETAINED_RUNS:
            return

        entries: list[tuple[str, str, Path]] = []
        for path in candidate_paths:
            updated_at = ""
            try:
                raw = json.loads(path.read_text(encoding="utf-8"))
                if isinstance(raw, dict):
                    updated_at = str(raw.get("updated_at", ""))
            except Exception:  # noqa: BLE001
                updated_at = ""
            entries.append((updated_at, path.stem, path))

        entries.sort(key=lambda item: (item[0], item[1]), reverse=True)
        for _, _, stale_path in entries[MAX_RETAINED_RUNS:]:
            with contextlib.suppress(OSError):
                stale_path.unlink()


def prepare_resume_context(
    checkpoint: RunCheckpoint,
    from_step: str | None = None,
) -> tuple[PipelineDefinition, dict[str, str], set[str]]:
    """Compute the pipeline definition, cached upstream context, and step set to re-execute."""
    from .dag import resolve_dependencies

    if checkpoint.pipeline_snapshot and checkpoint.pipeline_snapshot.get("steps"):
        definition = load_pipeline_from_dict(checkpoint.pipeline_snapshot)
    else:
        definition = get_pipeline_by_name(checkpoint.pipeline_name)

    step_names = [s.name for s in definition.steps]
    step_by_name = {s.name: s for s in definition.steps}
    step_status: dict[str, str] = {}
    step_output: dict[str, str] = {}

    for entry in checkpoint.steps:
        name = str(entry.get("name") or entry.get("step") or "")
        if not name:
            continue
        step_status[name] = str(entry.get("status", "idle"))
        if entry.get("output") is not None:
            step_output[name] = str(entry["output"])

    steps_to_run: set[str]
    if from_step is not None:
        clean_target = from_step.strip()
        if clean_target not in step_by_name:
            raise ValueError(
                f"Unknown step '{from_step}' in pipeline '{definition.name}'. "
                f"Available: {', '.join(step_names)}"
            )

        # Verify every transitive ancestor of clean_target completed in the parent run.
        resolved = resolve_dependencies(definition.steps)
        ancestors: set[str] = set()
        stack = list(resolved.get(clean_target, ()))
        while stack:
            anc = stack.pop()
            if anc in ancestors:
                continue
            ancestors.add(anc)
            stack.extend(resolved.get(anc, ()))

        for anc in step_names:
            if anc in ancestors:
                anc_status = step_status.get(anc, "idle")
                if anc_status != "completed":
                    raise ValueError(
                        f"Cannot resume from '{clean_target}': upstream dependency '{anc}' "
                        f"has status '{anc_status}' (must be 'completed')."
                    )

        steps_to_run = {clean_target} | downstream_step_names(definition.steps, clean_target)
        # Never fabricate 'completed' for uncompleted sibling/parallel branches: re-run them too.
        for name in step_names:
            if name not in steps_to_run and step_status.get(name) != "completed":
                steps_to_run.add(name)
                steps_to_run |= downstream_step_names(definition.steps, name)
    else:
        steps_to_run = set()
        for name in step_names:
            if step_status.get(name) != "completed":
                steps_to_run.add(name)
                steps_to_run |= downstream_step_names(definition.steps, name)
        if not steps_to_run:
            # All steps were completed; re-run from the final step by default.
            steps_to_run = {step_names[-1]} if step_names else set()

    cached_context: dict[str, str] = {"task": checkpoint.task}
    for step in definition.steps:
        if step.name in steps_to_run:
            continue
        if step_status.get(step.name) == "completed" and step.output_key:
            if step.name in step_output:
                cached_context[step.output_key] = step_output[step.name]
            elif step.output_key in checkpoint.context:
                cached_context[step.output_key] = checkpoint.context[step.output_key]

    return definition, cached_context, steps_to_run
