"""DAG dependency normalization, topological wave scheduling, and static validation."""

from __future__ import annotations

import re
import string
from collections.abc import Sequence

from .models import PipelineDefinition, PipelineStep, PipelineValidationResult

VALID_PERSONAS: frozenset[str] = frozenset(
    {"sakthai", "sakking", "saksee", "sakjules", "saksit", "saktan"}
)
SAFE_SLUG_RE: re.Pattern[str] = re.compile(r"^[a-z0-9][a-z0-9_-]{0,63}$")
SAFE_STEP_RE: re.Pattern[str] = re.compile(r"^[a-zA-Z0-9][a-zA-Z0-9_-]{0,63}$")
MAX_PIPELINE_STEPS: int = 20
MIN_ITERATIONS: int = 1
MAX_ITERATIONS: int = 50


def _legacy_stages(steps: Sequence[PipelineStep]) -> list[list[PipelineStep]]:
    """Group consecutive steps sharing the same non-empty parallel_group into legacy stages."""
    stages: list[list[PipelineStep]] = []
    current_group: list[PipelineStep] = []
    current_group_id: str | None = None

    for step in steps:
        if step.parallel_group:
            if current_group_id == step.parallel_group:
                current_group.append(step)
            else:
                if current_group:
                    stages.append(current_group)
                current_group = [step]
                current_group_id = step.parallel_group
        else:
            if current_group:
                stages.append(current_group)
                current_group = []
                current_group_id = None
            stages.append([step])

    if current_group:
        stages.append(current_group)

    return stages


def resolve_dependencies(steps: Sequence[PipelineStep]) -> dict[str, tuple[str, ...]]:
    """Normalize per-step dependencies, preserving legacy stage ordering when depends_on is empty.

    If a step specifies explicit ``depends_on``, those exact upstream names are used.
    Otherwise, the step implicitly depends on all steps in the immediately preceding
    legacy ``parallel_group`` stage (or none if it is in stage 0).
    """
    legacy = _legacy_stages(steps)
    stage_of: dict[str, int] = {}
    for stage_idx, stage_steps in enumerate(legacy):
        for s in stage_steps:
            stage_of[s.name] = stage_idx

    resolved: dict[str, tuple[str, ...]] = {}
    for step in steps:
        if step.depends_on:
            deduped = tuple(dict.fromkeys(dep.strip() for dep in step.depends_on if dep.strip()))
            resolved[step.name] = deduped
        else:
            stage_idx = stage_of.get(step.name, 0)
            if stage_idx == 0:
                resolved[step.name] = ()
            else:
                prev_stage = legacy[stage_idx - 1]
                resolved[step.name] = tuple(s.name for s in prev_stage)
    return resolved


def compute_execution_waves(steps: Sequence[PipelineStep]) -> list[list[PipelineStep]]:
    """Compute deterministic topological execution waves via Kahn's algorithm.

    Raises ``ValueError`` if any dependency is missing, self-referential, or cyclic.
    """
    if not steps:
        return []

    step_map: dict[str, PipelineStep] = {}
    order_index: dict[str, int] = {}
    for idx, step in enumerate(steps):
        if step.name in step_map:
            raise ValueError(f"Duplicate step name '{step.name}' in pipeline.")
        step_map[step.name] = step
        order_index[step.name] = idx

    resolved = resolve_dependencies(steps)
    in_degree: dict[str, int] = {s.name: 0 for s in steps}
    dependents: dict[str, list[str]] = {s.name: [] for s in steps}

    for step in steps:
        for dep in resolved[step.name]:
            if dep == step.name:
                raise ValueError(f"Step '{step.name}' cannot depend on itself.")
            if dep not in step_map:
                raise ValueError(f"Step '{step.name}' depends on unknown step '{dep}'.")
            in_degree[step.name] += 1
            dependents[dep].append(step.name)

    ready = [s.name for s in steps if in_degree[s.name] == 0]
    waves: list[list[PipelineStep]] = []
    visited = 0

    while ready:
        ready.sort(key=lambda name: order_index[name])
        waves.append([step_map[name] for name in ready])
        next_ready: list[str] = []
        for name in ready:
            visited += 1
            for child in dependents[name]:
                in_degree[child] -= 1
                if in_degree[child] == 0:
                    next_ready.append(child)
        ready = next_ready

    if visited != len(steps):
        cyclic_nodes = sorted(name for name, deg in in_degree.items() if deg > 0)
        raise ValueError(f"Circular dependency detected involving: {', '.join(cyclic_nodes)}")

    return waves


def _ancestors_of(step_name: str, resolved: dict[str, tuple[str, ...]]) -> set[str]:
    """Collect all transitive ancestor step names for a step."""
    ancestors: set[str] = set()
    stack = list(resolved.get(step_name, ()))
    while stack:
        node = stack.pop()
        if node in ancestors:
            continue
        ancestors.add(node)
        stack.extend(resolved.get(node, ()))
    return ancestors


def downstream_step_names(steps: Sequence[PipelineStep], start_step: str) -> set[str]:
    """Return all transitive downstream dependent step names of ``start_step``."""
    resolved = resolve_dependencies(steps)
    dependents: dict[str, list[str]] = {s.name: [] for s in steps}
    for step in steps:
        for dep in resolved.get(step.name, ()):
            if dep in dependents:
                dependents[dep].append(step.name)

    visited: set[str] = set()
    stack = list(dependents.get(start_step, ()))
    while stack:
        node = stack.pop()
        if node in visited:
            continue
        visited.add(node)
        stack.extend(dependents.get(node, ()))
    return visited


def _extract_template_fields(template: str) -> tuple[list[str], str | None]:
    """Parse ``{field}`` placeholders from a prompt template."""
    fields: list[str] = []
    try:
        for _, field_name, _, _ in string.Formatter().parse(template):
            if field_name is not None:
                root = field_name.split(".", 1)[0].split("[", 1)[0].strip()
                if root:
                    fields.append(root)
    except ValueError as exc:
        return [], str(exc)
    return fields, None


def validate_pipeline(definition: PipelineDefinition) -> PipelineValidationResult:
    """Validate pipeline naming, personas, DAG acyclicity, and template placeholders."""
    errors: list[str] = []
    warnings: list[str] = []

    if not SAFE_SLUG_RE.match(definition.name):
        errors.append(
            f"Invalid pipeline name '{definition.name}'. Must match ^[a-z0-9][a-z0-9_-]{{0,63}}$."
        )

    if not definition.steps:
        errors.append("Pipeline must contain at least one step.")
        return PipelineValidationResult(valid=False, errors=errors)

    if len(definition.steps) > MAX_PIPELINE_STEPS:
        errors.append(
            f"Pipeline has {len(definition.steps)} steps; maximum allowed is {MAX_PIPELINE_STEPS}."
        )

    seen_names: set[str] = set()
    for step in definition.steps:
        if not SAFE_STEP_RE.match(step.name):
            errors.append(
                f"Invalid step name '{step.name}'. Must match ^[a-zA-Z0-9][a-zA-Z0-9_-]{{0,63}}$."
            )
        if step.name in seen_names:
            errors.append(f"Duplicate step name '{step.name}'.")
        seen_names.add(step.name)

        persona = step.persona.strip().lower()
        if persona not in VALID_PERSONAS:
            errors.append(
                f"Step '{step.name}': Invalid persona '{step.persona}'. "
                f"Allowed: {', '.join(sorted(VALID_PERSONAS))}."
            )

        if (
            isinstance(step.max_iterations, bool)
            or not isinstance(step.max_iterations, int)
            or not (MIN_ITERATIONS <= step.max_iterations <= MAX_ITERATIONS)
        ):
            errors.append(
                f"Step '{step.name}': max_iterations must be between "
                f"{MIN_ITERATIONS} and {MAX_ITERATIONS}."
            )

        if not step.prompt_template or not step.prompt_template.strip():
            errors.append(f"Step '{step.name}': prompt_template must be non-empty.")

    resolved_map: dict[str, list[str]] = {}
    stages: list[list[str]] = []

    if not errors:
        resolved = resolve_dependencies(definition.steps)
        resolved_map = {name: list(deps) for name, deps in resolved.items()}
        try:
            waves = compute_execution_waves(definition.steps)
            stages = [[s.name for s in wave] for wave in waves]
        except ValueError as exc:
            errors.append(str(exc))
            return PipelineValidationResult(
                valid=False,
                errors=errors,
                warnings=warnings,
                stages=stages,
                resolved_dependencies=resolved_map,
            )

        output_key_by_step = {s.name: s.output_key for s in definition.steps if s.output_key}
        for step in definition.steps:
            fields, parse_error = _extract_template_fields(step.prompt_template)
            if parse_error is not None:
                errors.append(f"Step '{step.name}': Malformed prompt template ({parse_error}).")
                continue

            ancestors = _ancestors_of(step.name, resolved)
            available_vars = {"task"} | {
                output_key_by_step[anc] for anc in ancestors if anc in output_key_by_step
            }
            for field_name in dict.fromkeys(fields):
                if field_name not in available_vars:
                    warnings.append(
                        f"Step '{step.name}': Placeholder '{{{field_name}}}' is not produced "
                        "by any upstream dependency (available: "
                        f"{', '.join(sorted(available_vars))})."
                    )

    return PipelineValidationResult(
        valid=len(errors) == 0,
        errors=errors,
        warnings=warnings,
        stages=stages,
        resolved_dependencies=resolved_map,
    )
