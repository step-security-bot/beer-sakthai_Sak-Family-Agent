"""Data structures for multi-agent declarative pipelines and team orchestration."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class PipelineStep:
    """A single stage in a multi-agent team workflow."""

    name: str
    persona: str
    prompt_template: str
    with_skills: tuple[str, ...] = ()
    output_key: str = ""
    max_iterations: int = 8
    model: str | None = None
    provider: str | None = None
    parallel_group: str | None = None
    depends_on: tuple[str, ...] = ()
    continue_on_error: bool = False


@dataclass(frozen=True)
class PipelineDefinition:
    """Complete specification of a multi-agent team pipeline."""

    name: str
    description: str
    steps: tuple[PipelineStep, ...]
    version: str = "1.0"
    source: str = "builtin"
    fail_fast: bool = True


@dataclass(frozen=True)
class PipelineValidationResult:
    """Outcome of statically validating a pipeline definition and its DAG topology."""

    valid: bool
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    stages: list[list[str]] = field(default_factory=list)
    resolved_dependencies: dict[str, list[str]] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "valid": self.valid,
            "errors": list(self.errors),
            "warnings": list(self.warnings),
            "stages": [list(wave) for wave in self.stages],
            "resolved_dependencies": {k: list(v) for k, v in self.resolved_dependencies.items()},
        }


@dataclass
class RunCheckpoint:
    """Persisted execution snapshot for a multi-agent team pipeline run."""

    run_id: str
    pipeline_name: str
    task: str
    dry_run: bool
    status: str
    started_at: str
    updated_at: str
    total_duration_ms: float = 0.0
    total_tokens: int = 0
    context: dict[str, str] = field(default_factory=dict)
    steps: list[dict[str, Any]] = field(default_factory=list)
    pipeline_snapshot: dict[str, Any] = field(default_factory=dict)
    resumed_from: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "run_id": self.run_id,
            "pipeline_name": self.pipeline_name,
            "task": self.task,
            "dry_run": self.dry_run,
            "resumed_from": self.resumed_from,
            "status": self.status,
            "started_at": self.started_at,
            "updated_at": self.updated_at,
            "total_duration_ms": self.total_duration_ms,
            "total_tokens": self.total_tokens,
            "context": dict(self.context),
            "steps": list(self.steps),
            "pipeline_snapshot": dict(self.pipeline_snapshot),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> RunCheckpoint:
        return cls(
            run_id=str(data["run_id"]),
            pipeline_name=str(data["pipeline_name"]),
            task=str(data.get("task", "")),
            dry_run=bool(data.get("dry_run", False)),
            resumed_from=str(data["resumed_from"]) if data.get("resumed_from") else None,
            status=str(data.get("status", "unknown")),
            started_at=str(data.get("started_at", "")),
            updated_at=str(data.get("updated_at", "")),
            total_duration_ms=float(data.get("total_duration_ms", 0.0)),
            total_tokens=int(data.get("total_tokens", 0)),
            context={str(k): str(v) for k, v in (data.get("context") or {}).items()},
            steps=list(data.get("steps") or []),
            pipeline_snapshot=dict(data.get("pipeline_snapshot") or {}),
        )


@dataclass
class StepResult:
    """Execution result from an individual pipeline step."""

    step_name: str
    persona: str
    output: str
    iterations: int
    usage: dict[str, int]
    duration_seconds: float
    is_error: bool = False
    error_message: str | None = None


@dataclass
class PipelineResult:
    """Consolidated outcome of an end-to-end team workflow run."""

    pipeline_name: str
    task: str
    steps: list[StepResult] = field(default_factory=list)
    context: dict[str, Any] = field(default_factory=dict)
    total_duration_seconds: float = 0.0
    total_tokens: int = 0
    success: bool = True
    summary: str = ""
