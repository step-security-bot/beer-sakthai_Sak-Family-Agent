"""Tests for multi-agent team pipeline DAG topological scheduling and validation."""

from __future__ import annotations

import pytest

from sakthai.team.builtin_pipelines import BUILTIN_PIPELINES
from sakthai.team.dag import (
    MAX_PIPELINE_STEPS,
    compute_execution_waves,
    downstream_step_names,
    resolve_dependencies,
    validate_pipeline,
)
from sakthai.team.models import PipelineDefinition, PipelineStep, RunCheckpoint


def test_builtin_parallel_deep_dive_waves() -> None:
    defn = BUILTIN_PIPELINES["parallel-deep-dive"]
    waves = compute_execution_waves(defn.steps)
    assert [[s.name for s in wave] for wave in waves] == [
        ["research", "architecture"],
        ["synthesis"],
        ["ops_audit"],
    ]
    validation = validate_pipeline(defn)
    assert validation.valid is True
    assert validation.errors == []
    assert validation.warnings == []
    assert validation.stages == [
        ["research", "architecture"],
        ["synthesis"],
        ["ops_audit"],
    ]


def test_all_builtin_pipelines_validate_cleanly() -> None:
    for name, defn in BUILTIN_PIPELINES.items():
        res = validate_pipeline(defn)
        assert res.valid is True, f"{name} failed validation: {res.errors}"
        assert res.errors == []
        assert res.warnings == []


def test_mixed_depends_on_preserves_legacy_stage_order() -> None:
    """Cloning a legacy pipeline and adding depends_on on one step must not collapse earlier steps."""
    defn = PipelineDefinition(
        name="mixed-flow",
        description="Mixed legacy + explicit depends_on",
        steps=(
            PipelineStep(
                name="step1", persona="sakthai", prompt_template="{task}", output_key="o1"
            ),
            PipelineStep(name="step2", persona="sakking", prompt_template="{o1}", output_key="o2"),
            PipelineStep(
                name="step3",
                persona="saksee",
                prompt_template="{o1}",
                output_key="o3",
                depends_on=("step1",),
            ),
        ),
    )
    deps = resolve_dependencies(defn.steps)
    assert deps["step1"] == ()
    assert deps["step2"] == ("step1",)
    assert deps["step3"] == ("step1",)

    waves = compute_execution_waves(defn.steps)
    assert [[s.name for s in w] for w in waves] == [["step1"], ["step2", "step3"]]
    res = validate_pipeline(defn)
    assert res.valid is True
    assert res.warnings == []


def test_cycle_and_self_dependency_rejected() -> None:
    cyclic = PipelineDefinition(
        name="cyclic-flow",
        description="Cycle test",
        steps=(
            PipelineStep(name="a", persona="sakthai", prompt_template="{task}", depends_on=("b",)),
            PipelineStep(name="b", persona="sakking", prompt_template="{task}", depends_on=("a",)),
        ),
    )
    res_cycle = validate_pipeline(cyclic)
    assert res_cycle.valid is False
    assert any("Circular dependency" in err for err in res_cycle.errors)
    with pytest.raises(ValueError, match="Circular dependency"):
        compute_execution_waves(cyclic.steps)

    self_dep = PipelineDefinition(
        name="self-dep",
        description="Self dep test",
        steps=(
            PipelineStep(
                name="solo", persona="sakthai", prompt_template="{task}", depends_on=("solo",)
            ),
        ),
    )
    res_self = validate_pipeline(self_dep)
    assert res_self.valid is False
    assert any("cannot depend on itself" in err for err in res_self.errors)


def test_unknown_dependency_rejected() -> None:
    defn = PipelineDefinition(
        name="missing-dep",
        description="Unknown dep",
        steps=(
            PipelineStep(
                name="first", persona="sakthai", prompt_template="{task}", depends_on=("ghost",)
            ),
        ),
    )
    res = validate_pipeline(defn)
    assert res.valid is False
    assert any("unknown step 'ghost'" in err for err in res.errors)


def test_invalid_slug_persona_iterations_duplicates_and_max_steps() -> None:
    bad_slug = PipelineDefinition(
        name="../bad",
        description="Bad slug",
        steps=(PipelineStep(name="s1", persona="sakthai", prompt_template="{task}"),),
    )
    assert validate_pipeline(bad_slug).valid is False

    bad_persona = PipelineDefinition(
        name="good-slug",
        description="Bad persona",
        steps=(PipelineStep(name="s1", persona="evilbot", prompt_template="{task}"),),
    )
    res_persona = validate_pipeline(bad_persona)
    assert res_persona.valid is False
    assert any("Invalid persona" in err for err in res_persona.errors)

    bad_iters = PipelineDefinition(
        name="good-slug",
        description="Bad iterations",
        steps=(
            PipelineStep(name="s1", persona="sakthai", prompt_template="{task}", max_iterations=51),
        ),
    )
    assert validate_pipeline(bad_iters).valid is False

    dup_steps = PipelineDefinition(
        name="good-slug",
        description="Duplicate step names",
        steps=(
            PipelineStep(name="dup", persona="sakthai", prompt_template="{task}"),
            PipelineStep(name="dup", persona="sakking", prompt_template="{task}"),
        ),
    )
    res_dup = validate_pipeline(dup_steps)
    assert res_dup.valid is False
    assert any("Duplicate step name" in err for err in res_dup.errors)

    too_many = PipelineDefinition(
        name="too-many",
        description="Exceeds cap",
        steps=tuple(
            PipelineStep(name=f"s{i}", persona="sakthai", prompt_template="{task}")
            for i in range(MAX_PIPELINE_STEPS + 1)
        ),
    )
    res_many = validate_pipeline(too_many)
    assert res_many.valid is False
    assert any(str(MAX_PIPELINE_STEPS) in err for err in res_many.errors)


def test_template_variable_warnings_and_syntax_error() -> None:
    forward_ref = PipelineDefinition(
        name="forward-ref",
        description="Forward placeholder",
        steps=(
            PipelineStep(
                name="first",
                persona="sakthai",
                prompt_template="Use {later_key} and {task}",
                output_key="first_out",
            ),
            PipelineStep(
                name="second",
                persona="sakking",
                prompt_template="Use {first_out}",
                output_key="later_key",
            ),
        ),
    )
    res_warn = validate_pipeline(forward_ref)
    assert res_warn.valid is True
    assert any("later_key" in w for w in res_warn.warnings)

    bad_syntax = PipelineDefinition(
        name="bad-syntax",
        description="Broken format string",
        steps=(PipelineStep(name="broken", persona="sakthai", prompt_template="Hello {unclosed"),),
    )
    res_err = validate_pipeline(bad_syntax)
    assert res_err.valid is False
    assert any("Malformed prompt template" in e for e in res_err.errors)


def test_downstream_step_names() -> None:
    defn = BUILTIN_PIPELINES["parallel-deep-dive"]
    assert downstream_step_names(defn.steps, "research") == {"synthesis", "ops_audit"}
    assert downstream_step_names(defn.steps, "architecture") == {"synthesis", "ops_audit"}
    assert downstream_step_names(defn.steps, "ops_audit") == set()


def test_run_checkpoint_roundtrip() -> None:
    cp = RunCheckpoint(
        run_id="teamrun-abcdef1234",
        pipeline_name="code-review",
        task="Audit auth",
        dry_run=True,
        status="completed",
        started_at="2026-12-02T00:00:00Z",
        updated_at="2026-12-02T00:00:02Z",
        total_duration_ms=200.5,
        total_tokens=42,
        context={"task": "Audit auth", "scope": "ok"},
        steps=[{"name": "scope", "status": "completed"}],
        pipeline_snapshot={"name": "code-review", "steps": []},
        resumed_from="teamrun-0000000001",
    )
    raw = cp.to_dict()
    rehydrated = RunCheckpoint.from_dict(raw)
    assert rehydrated == cp
