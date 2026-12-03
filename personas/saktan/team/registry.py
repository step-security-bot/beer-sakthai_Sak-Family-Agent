"""Persistent registry for user-defined multi-agent team pipelines."""

from __future__ import annotations

import json
import logging
import os
import re
import tempfile
from pathlib import Path
from typing import Any

from ..agent_platform.safety import DataLossGuardrail
from ..config import redact_secrets
from .builtin_pipelines import BUILTIN_PIPELINES
from .dag import SAFE_SLUG_RE, compute_execution_waves, resolve_dependencies, validate_pipeline
from .models import PipelineDefinition, PipelineStep

logger = logging.getLogger(__name__)

_EMBEDDED_DESTRUCTIVE_RM_RE = re.compile(
    r"\brm\s+(?:"
    r"-[a-zA-Z]*r[a-zA-Z]*f|"
    r"-[a-zA-Z]*f[a-zA-Z]*r|"
    r"(?:-r|--recursive)\s+(?:-f|--force)|"
    r"(?:-f|--force)\s+(?:-r|--recursive)"
    r")\b"
)


def _parse_max_iterations(raw: Any, step_name: str) -> int:
    if isinstance(raw, bool):
        raise ValueError(f"Step '{step_name}': max_iterations must be an integer, not boolean.")
    if isinstance(raw, int):
        return raw
    if isinstance(raw, str) and raw.strip().lstrip("-").isdigit():
        return int(raw.strip())
    raise ValueError(f"Step '{step_name}': max_iterations must be an integer.")


class PipelineBlockedError(ValueError):
    """Raised when DataLossGuardrail blocks a destructive pipeline template."""

    def __init__(self, reason: str, impact: str = "") -> None:
        super().__init__(f"Pipeline template blocked by guardrail: {reason}")
        self.reason = reason
        self.impact = impact


def get_pipelines_dir(home: Path | str | None = None) -> Path:
    """Return the canonical directory storing custom team pipelines."""
    if home is not None:
        base = Path(home).expanduser().resolve()
    else:
        env_home = os.environ.get("SAKTHAI_HOME")
        base = (
            Path(env_home).expanduser().resolve()
            if env_home
            else (Path.home() / ".sakthai").resolve()
        )
    return base / "pipelines"


def _safe_pipeline_path(name: str, home: Path | str | None = None) -> Path:
    clean = name.strip()
    if not SAFE_SLUG_RE.match(clean):
        raise ValueError(
            f"Invalid pipeline name '{name}'. Must match ^[a-z0-9][a-z0-9_-]{{0,63}}$."
        )
    pipelines_dir = get_pipelines_dir(home).resolve()
    target = (pipelines_dir / f"{clean}.json").resolve()
    if not target.is_relative_to(pipelines_dir):
        raise ValueError(f"Path traversal blocked for pipeline '{name}'.")
    return target


def parse_pipeline_payload(raw_text: str, fmt: str | None = None) -> dict[str, Any]:
    """Parse JSON or YAML pipeline text into a raw dict."""
    text = raw_text.strip()
    if not text:
        raise ValueError("Pipeline payload must not be empty.")

    hint = (fmt or "").strip().lower()
    if hint == "json":
        data = json.loads(text)
    elif hint in ("yaml", "yml"):
        import yaml

        data = yaml.safe_load(text)
    else:
        try:
            data = json.loads(text)
        except json.JSONDecodeError:
            import yaml

            data = yaml.safe_load(text)

    if not isinstance(data, dict):
        raise ValueError("Expected top-level mapping/object for pipeline payload.")
    return data


def _build_definition_from_dict(
    data: dict[str, Any], *, default_source: str = "custom"
) -> PipelineDefinition:
    if not isinstance(data, dict):
        raise ValueError("Expected top-level mapping/object for pipeline payload.")
    name = str(data.get("name", "")).strip()
    description = str(data.get("description", "")).strip()
    version = str(data.get("version", "1.0")).strip() or "1.0"
    fail_fast = bool(data.get("fail_fast", True))
    source = str(data.get("source") or default_source)

    raw_steps = data.get("steps", [])
    if not isinstance(raw_steps, list) or not raw_steps:
        raise ValueError("Pipeline must contain at least one step in 'steps'.")

    steps: list[PipelineStep] = []
    for step_data in raw_steps:
        if not isinstance(step_data, dict):
            raise ValueError("Each entry in 'steps' must be an object.")
        raw_deps = step_data.get("depends_on") or ()
        deps: tuple[str, ...]
        if isinstance(raw_deps, str):
            deps = (raw_deps.strip(),) if raw_deps.strip() else ()
        elif isinstance(raw_deps, list | tuple):
            deps = tuple(str(d).strip() for d in raw_deps if str(d).strip())
        else:
            deps = ()

        raw_skills = step_data.get("with_skills") or ()
        skills = (
            tuple(str(sk).strip() for sk in raw_skills if str(sk).strip())
            if isinstance(raw_skills, list | tuple)
            else ()
        )

        parallel_raw = step_data.get("parallel_group")
        parallel_group = str(parallel_raw).strip() if parallel_raw else None
        step_name = str(step_data.get("name", "")).strip()
        max_iter = _parse_max_iterations(
            step_data.get("max_iterations", 8) if "max_iterations" in step_data else 8,
            step_name or "step",
        )

        steps.append(
            PipelineStep(
                name=step_name,
                persona=str(step_data.get("persona", "sakthai")).strip().lower(),
                prompt_template=str(step_data.get("prompt_template", "")),
                with_skills=skills,
                output_key=str(step_data.get("output_key", "")).strip(),
                max_iterations=max_iter,
                model=str(step_data["model"]).strip() if step_data.get("model") else None,
                provider=str(step_data["provider"]).strip() if step_data.get("provider") else None,
                parallel_group=parallel_group,
                depends_on=deps,
                continue_on_error=bool(step_data.get("continue_on_error", False)),
            )
        )

    return PipelineDefinition(
        name=name,
        description=description,
        steps=tuple(steps),
        version=version,
        source=source,
        fail_fast=fail_fast,
    )


def serialize_pipeline(defn: PipelineDefinition) -> dict[str, Any]:
    """Serialize a PipelineDefinition with resolved DAG waves and dependencies."""
    resolved = resolve_dependencies(defn.steps)
    try:
        waves = compute_execution_waves(defn.steps)
        stages = [[s.name for s in wave] for wave in waves]
    except ValueError:
        stages = [[s.name] for s in defn.steps]

    steps_meta = [
        {
            "index": idx,
            "name": s.name,
            "persona": s.persona,
            "prompt_template": s.prompt_template,
            "with_skills": list(s.with_skills),
            "output_key": s.output_key,
            "max_iterations": s.max_iterations,
            "model": s.model,
            "provider": s.provider,
            "parallel_group": s.parallel_group,
            "depends_on": list(s.depends_on),
            "continue_on_error": s.continue_on_error,
        }
        for idx, s in enumerate(defn.steps)
    ]

    return {
        "name": defn.name,
        "description": defn.description,
        "version": defn.version,
        "source": defn.source,
        "fail_fast": defn.fail_fast,
        "steps_count": len(defn.steps),
        "stages": stages,
        "resolved_dependencies": {k: list(v) for k, v in resolved.items()},
        "steps": steps_meta,
    }


def _load_custom_file(path: Path) -> PipelineDefinition | None:
    try:
        text = path.read_text(encoding="utf-8")
        fmt = "yaml" if path.suffix.lower() in (".yaml", ".yml") else "json"
        data = parse_pipeline_payload(text, fmt=fmt)
        defn = _build_definition_from_dict(data, default_source="custom")
        resolved_name = defn.name or path.stem
        if resolved_name in BUILTIN_PIPELINES:
            return None
        return PipelineDefinition(
            name=resolved_name,
            description=defn.description,
            steps=defn.steps,
            version=defn.version,
            source="custom",
            fail_fast=defn.fail_fast,
        )
    except Exception as exc:  # noqa: BLE001
        logger.warning("Skipping invalid custom pipeline file %s: %s", path, exc)
        return None


def list_all_pipelines(home: Path | str | None = None) -> list[PipelineDefinition]:
    """Return canonical built-in pipelines followed by sorted custom pipelines."""
    result: list[PipelineDefinition] = list(BUILTIN_PIPELINES.values())
    pipelines_dir = get_pipelines_dir(home).resolve()
    if not pipelines_dir.is_dir():
        return result

    suffix_rank = {".json": 0, ".yaml": 1, ".yml": 2}
    candidates = sorted(
        pipelines_dir.iterdir(),
        key=lambda p: (suffix_rank.get(p.suffix.lower(), 99), p.name),
    )

    custom_by_name: dict[str, PipelineDefinition] = {}
    for file_path in candidates:
        if not file_path.is_file() or file_path.suffix.lower() not in suffix_rank:
            continue
        if not SAFE_SLUG_RE.match(file_path.stem):
            continue
        resolved_candidate = file_path.resolve()
        if not resolved_candidate.is_relative_to(pipelines_dir):
            continue
        loaded = _load_custom_file(resolved_candidate)
        if (
            loaded is not None
            and loaded.name not in BUILTIN_PIPELINES
            and loaded.name not in custom_by_name
        ):
            custom_by_name[loaded.name] = loaded

    for name in sorted(custom_by_name):
        result.append(custom_by_name[name])
    return result


def get_pipeline_by_name(name: str, home: Path | str | None = None) -> PipelineDefinition:
    """Resolve a pipeline by name from built-ins first, then the custom registry."""
    clean = name.strip()
    if clean in BUILTIN_PIPELINES:
        return BUILTIN_PIPELINES[clean]

    lowered = clean.lower()
    if lowered in BUILTIN_PIPELINES:
        return BUILTIN_PIPELINES[lowered]

    pipelines_dir = get_pipelines_dir(home).resolve()
    target = _safe_pipeline_path(lowered, home=home)
    candidates = [
        target,
        target.with_suffix(".yaml"),
        target.with_suffix(".yml"),
    ]
    for candidate in candidates:
        resolved_candidate = candidate.resolve()
        if not resolved_candidate.is_relative_to(pipelines_dir):
            continue
        if resolved_candidate.is_file():
            loaded = _load_custom_file(resolved_candidate)
            if loaded is not None:
                return loaded

    available = ", ".join(p.name for p in list_all_pipelines(home=home))
    raise ValueError(f"Unknown pipeline '{name}'. Available: {available}")


def save_custom_pipeline(
    data: dict[str, Any],
    *,
    home: Path | str | None = None,
) -> PipelineDefinition:
    """Validate, sanitize, guardrail-check, and atomically persist a custom pipeline."""
    defn = _build_definition_from_dict(data, default_source="custom")
    if defn.name in BUILTIN_PIPELINES:
        raise ValueError(
            f"Cannot modify built-in pipeline '{defn.name}'. Clone it under a new name instead."
        )

    validation = validate_pipeline(defn)
    if not validation.valid:
        raise ValueError("; ".join(validation.errors))

    # Security: hard-block destructive payloads in reusable templates (no token echo).
    guardrail = DataLossGuardrail()
    texts_to_check = [defn.description, *(step.prompt_template for step in defn.steps)]
    for text in texts_to_check:
        if not text:
            continue
        check = guardrail.verify_or_halt(text)
        if check.blocked:
            raise PipelineBlockedError(reason=check.reason, impact=check.impact)
        if _EMBEDDED_DESTRUCTIVE_RM_RE.search(text):
            raise PipelineBlockedError(
                reason="Destructive recursive file deletion embedded in template",
                impact="Potential data loss from embedded rm -rf command",
            )

    # Security: scrub secrets before persisting to disk.
    sanitized_steps = tuple(
        PipelineStep(
            name=s.name,
            persona=s.persona,
            prompt_template=redact_secrets(s.prompt_template),
            with_skills=s.with_skills,
            output_key=s.output_key,
            max_iterations=s.max_iterations,
            model=s.model,
            provider=s.provider,
            parallel_group=s.parallel_group,
            depends_on=s.depends_on,
            continue_on_error=s.continue_on_error,
        )
        for s in defn.steps
    )
    sanitized = PipelineDefinition(
        name=defn.name,
        description=redact_secrets(defn.description),
        steps=sanitized_steps,
        version=defn.version,
        source="custom",
        fail_fast=defn.fail_fast,
    )

    target = _safe_pipeline_path(sanitized.name, home=home)
    target.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(serialize_pipeline(sanitized), indent=2, ensure_ascii=False)

    fd, tmp_name = tempfile.mkstemp(
        dir=str(target.parent), prefix=f".{sanitized.name}.", suffix=".tmp"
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

    return sanitized


def delete_custom_pipeline(name: str, *, home: Path | str | None = None) -> bool:
    """Delete a custom pipeline from disk. Built-ins cannot be deleted."""
    clean = name.strip()
    if clean.lower() in BUILTIN_PIPELINES:
        raise ValueError(f"Cannot modify built-in pipeline '{clean.lower()}'.")

    target = _safe_pipeline_path(clean, home=home)
    deleted = False
    for candidate in (target, target.with_suffix(".yaml"), target.with_suffix(".yml")):
        if candidate.is_file():
            candidate.unlink()
            deleted = True
    return deleted
