# Visual Multi-Agent Team & Workflow Orchestrator Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Upgrade the Sak Agent Dashboard's Pipelines tab and shared Python `sakthai.team` + Runtime Gateway + CLI stack into an interactive, fail-closed secure, zero-cost-safe Visual Multi-Agent Team & Workflow Orchestrator with custom DAG persistence, parallel wave streaming, and step-level checkpoint resume.

**Architecture:** All DAG validation/scheduling (`dag.py`), custom pipeline storage (`registry.py`), checkpoint/resume persistence (`checkpoints.py`), and parallel/dry-run streaming live once in `personas/sakthai/team/`. Both Runtime Gateway (`/v1/team/*`) and CLI (`sakthai team ...`) invoke this shared core, while Next.js API routes (`/api/gateway/team*`) enforce fail-closed Bearer auth and cascade Gateway -> local Python CLI fallback -> Vercel/Demo dry-run simulation for the modular React DAG canvas and builder UI.

**Tech Stack:** Python 3.11+ (`uv`, `pytest`, `click`, `PyYAML`, `concurrent.futures`, `queue`), TypeScript 5 / Next.js 16 / React 19 / Tailwind CSS / Vitest / Testing Library.

**Spec:** [docs/superpowers/specs/2026-12-02-visual-team-orchestrator-design.md](../specs/2026-12-02-visual-team-orchestrator-design.md)

## Global Constraints

- Core Python package lives in `personas/sakthai/`; every edit under `personas/sakthai/` MUST be synced across all 6 personas via `make sync-personas` before tests/commits.
- Python test coverage floor is strictly `>= 96%` (`make test`), `make lint` (Ruff 100-char line length), `uv run mypy personas/sakthai`, and `uv run bandit -c pyproject.toml -r personas/sakthai` must all pass with 0 issues.
- Dashboard `npm --prefix apps/sak_agent_dashboard test`, `npm run lint` (0 errors, 0 warnings), `npm run build`, and `npm run test:workflows` must all pass.
- Zero heavy graph libraries (no React Flow / D3 graph packages); DAG canvas uses native React + CSS grid + SVG connectors.
- `--dry-run` MUST default to `true` in the dashboard UI (`$0.00` preflight safety).
- Fail-closed Bearer token auth (`503` if unset, `401` on `crypto.timingSafeEqual` mismatch) on all mutating, execution, and run-history Next.js routes, except explicit Hosted/Demo dry-run mode.
- Strict allow-lists (`SAFE_SLUG_RE = ^[a-z0-9][a-z0-9_-]{0,63}$`, `SAFE_RUN_ID_RE = ^teamrun-[a-f0-9]{8,16}$`), canonical `path.resolve` / `Path.resolve().is_relative_to(...)` boundary checks, `shell: false`, allow-listed subprocess `env`, and async `fs.promises` (zero CodeQL `js/path-injection` or `JS-PERF-003` alerts).
- Existing `tests/test_team_gateway_coverage.py` and `stream_pipeline_events` contracts MUST remain 100% backward-compatible.
- Never auto-merge PRs (`gh pr merge` / `--auto` strictly forbidden).

## Review Focus

1. **Cloning a legacy built-in and adding `depends_on` on one downstream step:** Per-step normalization must preserve earlier implicit stage dependencies rather than collapsing prior steps into Wave 0 (tested in Task 1 & Task 6).
2. **Path traversal or malformed identifiers in pipeline slug or `run_id` (`../secret`, `teamrun-../../etc`):** Must be rejected with `ValueError` / HTTP `400` before touching the filesystem in both Python and Next.js routes (tested in Task 2, Task 3, & Task 5).
3. **Destructive prompt template or embedded API key saved in a custom pipeline:** `redact_secrets` must scrub secrets and `DataLossGuardrail` must hard-block (`403` / `blocked`, no self-approvable token echoed) on both Gateway and offline CLI save paths (tested in Task 2 & Task 4).
4. **Concurrent parallel wave where one branch fails while another succeeds:** Worker threads must cleanly drain queued events without deadlocking, persist both completed and failed step statuses to the checkpoint, and skip downstream dependents when `fail_fast=True` (tested in Task 4).
5. **Unauthenticated browser or `0.0.0.0:3000` caller hitting `/api/gateway/team`, `/stream`, or `/runs` when `SAKTHAI_RUNNER_SECRET` is unset vs. mismatched:** Must return `503` (unset) or `401` (wrong token) without spawning `uv` or reading `~/.sakthai/`, while Hosted/Demo dry-run remains usable without a token (tested in Task 5 & Task 6).

---

## File Structure Map

| File | Responsibility |
|---|---|
| `personas/sakthai/team/models.py` | Extended `PipelineStep`, `PipelineDefinition`, new `PipelineValidationResult` and `RunCheckpoint` dataclasses |
| `personas/sakthai/team/dag.py` | Validation, per-step dependency normalization, Kahn's topological wave scheduler, cycle detection, `{var}` static analysis |
| `personas/sakthai/team/registry.py` | Safe `~/.sakthai/pipelines/` CRUD, built-in immutability, `redact_secrets`, `DataLossGuardrail` hard-block, JSON/YAML serialization |
| `personas/sakthai/team/checkpoints.py` | Safe `~/.sakthai/team_runs/` atomic persistence, redaction/truncation, 100-run retention pruning, `prepare_resume_context` |
| `personas/sakthai/team/engine.py` | Upgrade `get_pipeline`, `load_pipeline_from_dict`, and `run_pipeline` for DAG waves, `dry_run`, `fail_fast`, `continue_on_error` |
| `personas/sakthai/team/gateway.py` | Upgrade `GatewayTeamOrchestrator` for custom pipelines, parallel wave SSE streaming via `queue.Queue`, `dry_run`, checkpoints, resume |
| `personas/sakthai/team/__init__.py` | Re-export new public types and helpers |
| `personas/sakthai/gateway/router.py` & `server.py` | Wire `/v1/team/pipelines/save`, `/validate`, `DELETE /v1/team/pipelines/<name>`, `/v1/team/runs`, `/v1/team/runs/<run_id>`, and extended `/stream` |
| `personas/sakthai/cli/team.py` | Add `--json` on `list`, `validate`, `save`, `delete`, `runs`, `resume`, and `--dry-run` + `--stream-events` on `run` |
| `apps/sak_agent_dashboard/src/lib/team-api.ts` | Shared fail-closed auth (`requireOrchestratorAuth`), sanitized subprocess env, async repo root, CLI runner, Demo dry-run simulator, canonical 5 built-ins |
| `apps/sak_agent_dashboard/src/app/api/gateway/team/route.ts` | Gateway-first + offline CLI fallback `GET`/`POST`/`DELETE` for pipelines |
| `apps/sak_agent_dashboard/src/app/api/gateway/team/stream/route.ts` | 3-tier SSE execution (Gateway -> Local CLI `--stream-events` -> Demo dry-run) with fail-closed auth & idempotent `safeClose` |
| `apps/sak_agent_dashboard/src/app/api/gateway/team/runs/route.ts` | Fail-closed `GET` run checkpoint list and detail endpoint |
| `apps/sak_agent_dashboard/src/components/pipelines/types.ts` & `dag-utils.ts` | Frontend types, canonical 5 built-ins, client-side wave calculator/validator, JSON/YAML import/export |
| `apps/sak_agent_dashboard/src/components/pipelines/PipelineDagCanvas.tsx` | Native interactive wave/lane DAG canvas with SVG fan-out/fan-in edges and per-node "Retry from here" |
| `apps/sak_agent_dashboard/src/components/pipelines/PipelineBuilderModal.tsx` | New/Edit/Clone pipeline modal with step editor, `{var}` chips, live validation, YAML/JSON import/export |
| `apps/sak_agent_dashboard/src/components/pipelines/RunHistoryPanel.tsx` | Collapsible run history inspector loading checkpoints onto the DAG canvas |
| `apps/sak_agent_dashboard/src/components/TeamPipelineVisualizer.tsx` | Upgraded orchestrator shell with Dry-Run default ON, `sessionStorage` auth token unlock, mode badge, Builder & History controls |

---

### Task 1: Extended Team Models & DAG Topological Scheduler

**Files:**
- Modify: `personas/sakthai/team/models.py`
- Create: `personas/sakthai/team/dag.py`
- Test: `tests/test_team_dag.py`

**Interfaces:**
- Consumes: `personas/sakthai/team/builtin_pipelines.py` (`BUILTIN_PIPELINES`)
- Produces:
  - `PipelineStep(..., depends_on: tuple[str, ...] = (), continue_on_error: bool = False)`
  - `PipelineDefinition(..., source: str = "builtin", fail_fast: bool = True)`
  - `PipelineValidationResult(valid: bool, errors: list[str], warnings: list[str], stages: list[list[str]], resolved_dependencies: dict[str, list[str]])`
  - `RunCheckpoint(...)` with `to_dict()` / `from_dict(data)`
  - `VALID_PERSONAS: frozenset[str]`, `SAFE_SLUG_RE: re.Pattern[str]`, `SAFE_STEP_RE: re.Pattern[str]`, `MAX_PIPELINE_STEPS = 20`
  - `resolve_dependencies(steps: Sequence[PipelineStep]) -> dict[str, tuple[str, ...]]`
  - `compute_execution_waves(steps: Sequence[PipelineStep]) -> list[list[PipelineStep]]`
  - `validate_pipeline(definition: PipelineDefinition) -> PipelineValidationResult`
  - `downstream_step_names(steps: Sequence[PipelineStep], start_step: str) -> set[str]`

- [ ] **Step 1: Write failing tests in `tests/test_team_dag.py`**

Cover:
- `test_builtin_parallel_deep_dive_waves`: `parallel-deep-dive` resolves to `[["research", "architecture"], ["synthesis"], ["ops_audit"]]`.
- `test_mixed_depends_on_preserves_legacy_stage_order` (Review Focus #1): 3-step pipeline where step 1 & 2 have empty `depends_on` and step 3 sets `depends_on=("step1",)` resolves step 2 as depending on step 1 (NOT collapsing step 2 into Wave 0), while step 3 runs in Wave 1 alongside step 2.
- `test_cycle_and_self_dependency_rejected`: cycle `A -> B -> A` and self-dep `A -> A` set `valid=False` with `"Circular dependency"` / `"cannot depend on itself"`.
- `test_invalid_slug_persona_and_max_steps`: rejects `../bad`, unknown persona `"evilbot"`, `max_iterations=0` or `51`, duplicate step names, and `21` steps (`MAX_PIPELINE_STEPS=20`).
- `test_template_variable_warnings_and_syntax_error`: forward reference `{later_key}` produces warning; unclosed `{broken` produces error; `{task}` and ancestor `{output_key}` produce zero warnings.
- `test_downstream_step_names`: returns transitive dependents for a given start step.

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run pytest tests/test_team_dag.py -v`  
Expected: FAIL (`ModuleNotFoundError: No module named 'sakthai.team.dag'`).

- [ ] **Step 3: Extend `personas/sakthai/team/models.py` and implement `personas/sakthai/team/dag.py`**

- Add `depends_on`, `continue_on_error` to `PipelineStep`; `source`, `fail_fast` to `PipelineDefinition`; add `PipelineValidationResult` and `RunCheckpoint` (`to_dict` / `from_dict`).
- Implement `dag.py`:
  - Per-step normalization: group consecutive non-empty `parallel_group` steps into legacy stages; for each step, use explicit `step.depends_on` if non-empty, else depend on all steps in the immediately preceding legacy stage.
  - Kahn's algorithm grouped wave-by-wave (preserving declaration order within each wave for determinism); raise `ValueError` on cycle or missing reference.
  - Template placeholder check using `string.Formatter().parse()` against `{"task"} | ancestor_output_keys`.

- [ ] **Step 4: Run tests to verify they pass**

Run: `uv run pytest tests/test_team_dag.py -v`  
Expected: PASS (all tests green).

- [ ] **Step 5: Commit**

```bash
git add personas/sakthai/team/models.py personas/sakthai/team/dag.py tests/test_team_dag.py
git commit -m "feat(team): add extended pipeline models and DAG topological scheduler"
```

---

### Task 2: Custom Pipeline Registry & Guardrail Security

**Files:**
- Create: `personas/sakthai/team/registry.py`
- Modify: `personas/sakthai/team/engine.py` (`load_pipeline_from_dict`, `get_pipeline`)
- Test: `tests/test_team_registry.py`

**Interfaces:**
- Consumes: `dag.py` (`SAFE_SLUG_RE`, `validate_pipeline`), `config.py` (`redact_secrets`), `agent/guardrails.py` (`DataLossGuardrail`), `builtin_pipelines.py` (`BUILTIN_PIPELINES`)
- Produces:
  - `PipelineBlockedError(ValueError)` (with `.reason: str`, `.impact: str`)
  - `get_pipelines_dir(home: Path | str | None = None) -> Path`
  - `serialize_pipeline(defn: PipelineDefinition) -> dict[str, Any]`
  - `list_all_pipelines(home: Path | str | None = None) -> list[PipelineDefinition]`
  - `get_pipeline_by_name(name: str, home: Path | str | None = None) -> PipelineDefinition`
  - `save_custom_pipeline(data: dict[str, Any], *, home: Path | str | None = None) -> PipelineDefinition`
  - `delete_custom_pipeline(name: str, *, home: Path | str | None = None) -> bool`
  - `parse_pipeline_payload(raw_text: str, fmt: str | None = None) -> dict[str, Any]`

- [ ] **Step 1: Write failing tests in `tests/test_team_registry.py`**

Cover:
- `test_save_list_get_delete_custom_pipeline`: saves custom DAG to `tmp_path / "pipelines" / "my-flow.json"`, appears in `list_all_pipelines` with `source="custom"`, loads via `get_pipeline_by_name`, deletes cleanly.
- `test_builtin_immutability`: saving or deleting `"code-review"` raises `ValueError` mentioning `"Cannot modify built-in pipeline"`.
- `test_path_traversal_rejected` (Review Focus #2): slugs `"../escape"`, `"a/b"`, `""`, `"BAD_UPPER"` raise `ValueError`.
- `test_secret_redaction_and_guardrail_hard_block` (Review Focus #3): saving a template containing `sk-1234567890abcdef1234567890` scrubs it on disk; saving a template containing `rm -rf / --no-preserve-root` raises `PipelineBlockedError` (no file written, no approval token echoed).
- `test_yaml_and_json_roundtrip`: `parse_pipeline_payload` parses both YAML and JSON; `serialize_pipeline` includes `stages`, `resolved_dependencies`, `depends_on`, `fail_fast`, `source`.

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run pytest tests/test_team_registry.py -v`  
Expected: FAIL (`ModuleNotFoundError: No module named 'sakthai.team.registry'`).

- [ ] **Step 3: Implement `personas/sakthai/team/registry.py` and wire `engine.py`**

- Validate slug with `SAFE_SLUG_RE`, resolve path under `pipelines_dir`, assert `target.resolve().is_relative_to(pipelines_dir.resolve())`.
- Update `load_pipeline_from_dict` in `engine.py` to parse `depends_on`, `continue_on_error`, `fail_fast`, `source`; update `get_pipeline` to check `BUILTIN_PIPELINES`, then `get_pipeline_by_name` (custom registry), then existing file path fallback.
- Atomic write via temp file in `pipelines_dir` + `os.replace`.

- [ ] **Step 4: Run tests to verify they pass**

Run: `uv run pytest tests/test_team_registry.py -v`  
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add personas/sakthai/team/registry.py personas/sakthai/team/engine.py tests/test_team_registry.py
git commit -m "feat(team): add custom pipeline registry with guardrail and path safety"
```

---

### Task 3: Run Checkpoint Store & Partial Step Resume

**Files:**
- Create: `personas/sakthai/team/checkpoints.py`
- Test: `tests/test_team_checkpoints.py`

**Interfaces:**
- Consumes: `models.py` (`RunCheckpoint`, `PipelineDefinition`), `dag.py` (`downstream_step_names`), `config.py` (`redact_secrets`), `engine.py` (`load_pipeline_from_dict`)
- Produces:
  - `SAFE_RUN_ID_RE: re.Pattern[str]` (`^teamrun-[a-f0-9]{8,16}$`)
  - `MAX_CHECKPOINT_STEP_CHARS = 32_000`
  - `MAX_RETAINED_RUNS = 100`
  - `CheckpointStore(home: Path | str | None = None)`:
    - `save(checkpoint: RunCheckpoint) -> Path`
    - `load(run_id: str) -> RunCheckpoint`
    - `list_runs(limit: int = 25) -> list[dict[str, Any]]`
  - `prepare_resume_context(checkpoint: RunCheckpoint, from_step: str | None = None) -> tuple[PipelineDefinition, dict[str, str], set[str]]` — returns `(pipeline_def, cached_context, steps_to_run)`

- [ ] **Step 1: Write failing tests in `tests/test_team_checkpoints.py`**

Cover:
- `test_save_load_and_list_runs`: atomic save, load by `run_id`, list sorted newest-first.
- `test_invalid_run_id_rejected` (Review Focus #2): `"../evil"`, `"teamrun-../../x"`, `"invalid"` raise `ValueError`.
- `test_redaction_and_truncation`: API key in `output`/`context` is redacted; output > 32,000 chars is truncated cleanly.
- `test_retention_pruning`: saving 105 checkpoints keeps at most 100 newest files on disk.
- `test_prepare_resume_from_failed_and_explicit_step`: auto-selects first failed step + transitive dependents while keeping completed upstream `context`; explicit `from_step` invalidates `from_step` and all downstream dependents while keeping upstream outputs.

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run pytest tests/test_team_checkpoints.py -v`  
Expected: FAIL (`ModuleNotFoundError: No module named 'sakthai.team.checkpoints'`).

- [ ] **Step 3: Implement `personas/sakthai/team/checkpoints.py`**

Implement `CheckpointStore` with `SAFE_RUN_ID_RE`, `is_relative_to` boundary check, `redact_secrets`, 32 KB ceiling, atomic `.tmp` + `os.replace`, and 100-run retention pruning, plus `prepare_resume_context`.

- [ ] **Step 4: Run tests to verify they pass**

Run: `uv run pytest tests/test_team_checkpoints.py -v`  
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add personas/sakthai/team/checkpoints.py tests/test_team_checkpoints.py
git commit -m "feat(team): add run checkpoint store and partial step resume"
```

---

### Task 4: Parallel/Dry-Run/Resume Streaming in Engine, Gateway & CLI (+ Fleet Sync)

**Files:**
- Modify: `personas/sakthai/team/engine.py`
- Modify: `personas/sakthai/team/gateway.py`
- Modify: `personas/sakthai/team/__init__.py`
- Modify: `personas/sakthai/gateway/router.py`
- Modify: `personas/sakthai/gateway/server.py`
- Modify: `personas/sakthai/cli/team.py`
- Sync: `personas/{sakking,saksee,saksit,sakjules,saktan}/...` via `make sync-personas`
- Test: `tests/test_gateway_team_stream.py` (extend) & `tests/test_team_cli_orchestrator.py` (create)

**Interfaces:**
- Consumes: `dag.py`, `registry.py`, `checkpoints.py`
- Produces:
  - `GatewayTeamOrchestrator`:
    - `list_pipelines() -> dict[str, Any]` (built-ins + custom, full step metadata, `stages`, `source`)
    - `validate_pipeline_spec(body: dict[str, Any]) -> dict[str, Any]`
    - `save_pipeline_spec(body: dict[str, Any]) -> dict[str, Any]`
    - `delete_pipeline_spec(name: str) -> dict[str, Any]`
    - `list_runs(limit: int = 25) -> dict[str, Any]`
    - `get_run(run_id: str) -> dict[str, Any]`
    - `stream_pipeline(pipeline_name, task, *, gateway_url=None, api_token=None, dry_run=False, resume_run_id=None, from_step=None, save_checkpoint=True)` — 100% backward-compatible SSE events (`pipeline_start`, `step_skipped`, `step_start`, `step_token`, `step_complete`, `step_failed`, `pipeline_complete`, `pipeline_error`)
  - Runtime Gateway HTTP routes:
    - `GET /v1/team/pipelines`, `POST /v1/team/pipelines/save`, `POST /v1/team/pipelines/validate`, `DELETE /v1/team/pipelines/<name>`
    - `GET /v1/team/runs`, `GET /v1/team/runs/<run_id>`
    - `POST /v1/team/pipelines/stream` accepting `dry_run`, `resume_run_id`, `from_step`
  - CLI commands (`sakthai team`):
    - `list [--json]`, `validate <name_or_path> [--json]`, `save <path_or_dash> [--json]`, `delete <name> [--json]`, `runs [--id <run_id>] [--limit 20] [--json]`, `run <pipeline> <task> [--dry-run] [--stream-events] [--verbose] [--json]`, `resume <run_id> [--from-step <step>] [--dry-run] [--stream-events] [--json]`

- [ ] **Step 1: Write failing tests in `tests/test_team_cli_orchestrator.py` and extend `tests/test_gateway_team_stream.py`**

Cover:
- Parallel wave streaming (`parallel-deep-dive` in dry-run & mocked router), verifying both parallel steps emit `step_start`/`step_complete` and fan-in `synthesis` receives both `{research_findings}` and `{tech_design}`.
- Partial failure inside a parallel wave (Review Focus #4): one branch fails while sibling succeeds; checkpoint saves both; downstream dependent emits `step_skipped(reason="upstream_failed")` when `fail_fast=True`.
- Dry-run `$0.00` streaming & checkpoint persistence + `resume_run_id` / `from_step` emitting `step_skipped(reason="cached_from_checkpoint")` for upstream steps and re-running target step.
- Gateway HTTP server tests for `POST /v1/team/pipelines/save` (200 valid, 403 built-in, 403 guardrail block without token echo), `POST /v1/team/pipelines/validate`, `DELETE /v1/team/pipelines/<name>`, `GET /v1/team/runs`, `GET /v1/team/runs/<run_id>`.
- CLI tests via Click `CliRunner` for `team list --json`, `team save - --json` (stdin), `team validate`, `team delete`, `team run --dry-run --stream-events` (valid NDJSON lines), `team resume <run_id> --from-step ... --dry-run --stream-events`, `team runs --json`.

- [ ] **Step 2: Run tests to verify they fail**

Run: `uv run pytest tests/test_team_cli_orchestrator.py tests/test_gateway_team_stream.py -v`  
Expected: FAIL.

- [ ] **Step 3: Implement engine, GatewayTeamOrchestrator, router/server routes, CLI commands, and run `make sync-personas`**

- Upgrade `engine.py` `run_pipeline` to use `compute_execution_waves` and support `dry_run: bool = False`.
- Upgrade `gateway.py` `GatewayTeamOrchestrator`:
  - Load pipelines via `get_pipeline_by_name` / `list_all_pipelines`.
  - Keep single-step wave execution inline (exact backward-compat with `tests/test_team_gateway_coverage.py`); use `ThreadPoolExecutor(max_workers=4)` + `queue.Queue` for multi-step parallel waves.
  - Embed `wave_index` and `depends_on` on `step_start`, preserve `step_failed`, `ok`, `failed_step`, `error`, and `steps[].dispatch_mode`.
  - Persist checkpoint after each wave via `CheckpointStore` (when `save_checkpoint=True` and not a unit test without writable home? Always save under resolved `SAKTHAI_HOME` — tests use `monkeypatch.setenv("SAKTHAI_HOME", ...)` or `checkpoint_store` injection).
- Wire `router.py`, `server.py` (including `do_DELETE` for `/v1/team/pipelines/<name>`), `cli/team.py`, and `__init__.py`.
- Run `make sync-personas`.

- [ ] **Step 4: Run Python verification suite**

Run: `uv run pytest tests/test_team_dag.py tests/test_team_registry.py tests/test_team_checkpoints.py tests/test_team_cli_orchestrator.py tests/test_gateway_team_stream.py tests/test_team_gateway_coverage.py tests/test_persona_package_parity.py -v`  
Expected: PASS (0 failures, 100% parity).

- [ ] **Step 5: Commit**

```bash
git add personas/ tests/
git commit -m "feat(team): add parallel DAG streaming, checkpoints, gateway routes, and CLI parity"
```

---

### Task 5: Fail-Closed Next.js Team Orchestrator API Routes

**Files:**
- Create: `apps/sak_agent_dashboard/src/lib/team-api.ts`
- Modify: `apps/sak_agent_dashboard/src/app/api/gateway/team/route.ts`
- Modify: `apps/sak_agent_dashboard/src/app/api/gateway/team/stream/route.ts`
- Create: `apps/sak_agent_dashboard/src/app/api/gateway/team/runs/route.ts`
- Test: `apps/sak_agent_dashboard/src/tests/team-api.test.ts`

**Interfaces:**
- Consumes: Runtime Gateway `/v1/team/*` HTTP API & Python CLI `uv run sakthai team ...`
- Produces:
  - `GET /api/gateway/team` -> `{ ok, mode: "gateway" | "local" | "demo", count, pipelines }`
  - `POST /api/gateway/team` (`{ action: "save" | "validate" | "run", ... }`) -> fail-closed `503`/`401`, Gateway-first with local CLI fallback (`uv run sakthai team save - --json` over stdin)
  - `DELETE /api/gateway/team?name=<slug>` -> fail-closed `503`/`401`, Gateway-first with local CLI fallback
  - `GET/POST /api/gateway/team/stream` -> fail-closed `503`/`401` (except explicit Hosted/Demo dry-run), 3-tier Gateway -> Local CLI `--stream-events` -> Hosted/Demo dry-run SSE with idempotent `safeClose` & `SIGTERM` on abort
  - `GET /api/gateway/team/runs` (`?limit=25` or `?id=<run_id>`) -> fail-closed `503`/`401`, Gateway-first with local CLI fallback

- [ ] **Step 1: Write failing tests in `apps/sak_agent_dashboard/src/tests/team-api.test.ts`**

Cover:
- Fail-closed auth (Review Focus #5): unset secret returns `503`, wrong Bearer returns `401` on `POST /api/gateway/team`, `DELETE /api/gateway/team`, `POST /api/gateway/team/stream` (non-demo), and `GET /api/gateway/team/runs` without spawning `uv`.
- Valid Bearer token passes through to Gateway proxy or local CLI fallback (`mocked child_process.spawn`).
- Path traversal / invalid slug (`../escape`) and invalid `run_id` (`../bad`) rejected with `400` (Review Focus #2).
- Demo/Hosted dry-run (`demo: true, dry_run: true`) streams deterministic SSE events without requiring a token; Demo live (`demo: true, dry_run: false`) emits `pipeline_error`.
- Idempotent `safeClose` when mocked child emits both `error` and `close`.

- [ ] **Step 2: Run test to verify it fails**

Run: `npm --prefix apps/sak_agent_dashboard test -- src/tests/team-api.test.ts`  
Expected: FAIL (`Cannot find module '@/lib/team-api'`).

- [ ] **Step 3: Implement `team-api.ts` and update/create the 3 team API routes**

- Implement `requireOrchestratorAuth` using `crypto.timingSafeEqual` (same secret lookup order as `runner/route.ts`: `SAKTHAI_RUNNER_SECRET || SAKTHAI_RUNNER_TOKEN || SAKTHAI_API_TOKEN`).
- Implement `sanitizedSubprocessEnv()` matching `runner/route.ts` allow-list.
- Implement async cached `findRepoRoot()` via `fs.promises.access` (zero `fs.existsSync`).
- Pipe JSON payloads to `uv run sakthai team save - --json` via `child.stdin.end(...)` (zero temp files, `shell: false`).
- Translate NDJSON lines from `uv run sakthai team run/resume --stream-events` into SSE `event: <evt.event>\ndata: <line>\n\n` frames.

- [ ] **Step 4: Run tests to verify they pass**

Run: `npm --prefix apps/sak_agent_dashboard test -- src/tests/team-api.test.ts`  
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add apps/sak_agent_dashboard/src/lib/team-api.ts apps/sak_agent_dashboard/src/app/api/gateway/team/ apps/sak_agent_dashboard/src/tests/team-api.test.ts
git commit -m "feat(dashboard): add fail-closed team orchestrator API routes with CLI and demo fallback"
```

---

### Task 6: Interactive DAG Canvas, Pipeline Builder Modal, Run History & Orchestrator UI

**Files:**
- Create: `apps/sak_agent_dashboard/src/components/pipelines/types.ts`
- Create: `apps/sak_agent_dashboard/src/components/pipelines/dag-utils.ts`
- Create: `apps/sak_agent_dashboard/src/components/pipelines/PipelineDagCanvas.tsx`
- Create: `apps/sak_agent_dashboard/src/components/pipelines/PipelineBuilderModal.tsx`
- Create: `apps/sak_agent_dashboard/src/components/pipelines/RunHistoryPanel.tsx`
- Modify: `apps/sak_agent_dashboard/src/components/TeamPipelineVisualizer.tsx`
- Modify: `apps/sak_agent_dashboard/src/tests/pipeline_visualizer.test.tsx`
- Create: `apps/sak_agent_dashboard/src/tests/team-orchestrator.test.tsx`

**Interfaces:**
- Consumes: `/api/gateway/team`, `/api/gateway/team/stream`, `/api/gateway/team/runs`, `PersonaAvatar`
- Produces:
  - `TeamPipelineVisualizer` (default tab view for `"pipelines"` in `src/app/page.tsx`)
  - Pure utilities in `dag-utils.ts`: `CANONICAL_BUILTIN_PIPELINES`, `resolveDependencies`, `computeExecutionWaves`, `validatePipelineDraft`, `exportPipelineYaml`, `parsePipelineImport`

- [ ] **Step 1: Write failing tests in `src/tests/team-orchestrator.test.tsx` and update `src/tests/pipeline_visualizer.test.tsx`**

Cover:
- `dag-utils.ts`: canonical 5 built-ins, `parallel-deep-dive` wave layout (`[research, architecture]` in Wave 0), mixed `depends_on` preservation (Review Focus #1), cycle error, forward-variable warning, JSON & YAML import/export.
- `TeamPipelineVisualizer`:
  - Renders canonical 5 built-ins (`feature-delivery`, `code-review`, `research-brief`, `daily-sync`, `parallel-deep-dive`), Dry-Run toggle defaulted **ON** (`"Run Dry-Run Preflight"` CTA; toggling OFF switches to `"Execute Live Pipeline"`).
  - `sessionStorage` Bearer token unlock input sends `Authorization: Bearer <token>` on `/api/gateway/team/stream` and `/api/gateway/team/runs` (Review Focus #5).
  - Clicking **Clone & Customize** opens `PipelineBuilderModal` with auto-materialized `depends_on`, validates live, and submits `POST /api/gateway/team` (`action: "save"`).
  - Opening **Run History** loads `/api/gateway/team/runs`, selecting a failed run renders its node states on `PipelineDagCanvas`, and clicking **"Retry from here"** dispatches `POST /api/gateway/team/stream` with `resume_run_id` and `from_step`.
- Update `pipeline_visualizer.test.tsx` to align with canonical 5 built-ins, fail-closed auth test setup, and Dry-Run CTA.

- [ ] **Step 2: Run tests to verify they fail**

Run: `npm --prefix apps/sak_agent_dashboard test -- src/tests/team-orchestrator.test.tsx src/tests/pipeline_visualizer.test.tsx`  
Expected: FAIL.

- [ ] **Step 3: Implement `components/pipelines/*` and upgrade `TeamPipelineVisualizer.tsx`**

- Build clean, responsive Tailwind components matching `bg-panel`, `bg-canvas`, `border-line`, `text-hue-*` tokens.
- Keep zero ESLint warnings (`react-hooks/exhaustive-deps`, no unused vars, no non-null assertions `!` — avoiding `TS-QUAL-004`).
- Store auth token exclusively in `sessionStorage` (`sakthai_orchestrator_token`) with a Clear/Lock button.

- [ ] **Step 4: Run dashboard test suite, lint, and build**

Run:
```bash
npm --prefix apps/sak_agent_dashboard test -- src/tests/team-orchestrator.test.tsx src/tests/pipeline_visualizer.test.tsx src/tests/team-api.test.ts
npm --prefix apps/sak_agent_dashboard run lint
npm --prefix apps/sak_agent_dashboard run build
```
Expected: All Vitest tests PASS, ESLint 0 errors / 0 warnings, Next.js build succeeds cleanly.

- [ ] **Step 5: Commit**

```bash
git add apps/sak_agent_dashboard/src/components/ apps/sak_agent_dashboard/src/tests/
git commit -m "feat(dashboard): add visual multi-agent DAG canvas, builder modal, and run history resume"
```

---

### Task 7: Full-Stack Verification, Quality Gates, `PLAN.md` Completion & PR Delivery

**Files:**
- Modify: `PLAN.md` (mark Section 34 tasks `[x] 2026-12-02` + update Sub-Plans table)

- [ ] **Step 1: Run all repository quality gates**

```bash
make sync-personas
git diff --check
make lint
uv run mypy personas/sakthai
uv run bandit -c pyproject.toml -r personas/sakthai
make test
npm --prefix apps/sak_agent_dashboard test
npm --prefix apps/sak_agent_dashboard run lint
npm --prefix apps/sak_agent_dashboard run build
npm --prefix apps/sak_agent_dashboard run test:workflows
```
Expected: Every single command exits `0`, Python coverage `>= 96.0%`, 0 bandit/mypy/ruff/eslint issues.

- [ ] **Step 2: Update `PLAN.md` Section 34 checkboxes to `[x] 2026-12-02` and re-read to verify surrounding content intact**

- [ ] **Step 3: Rebase onto latest `origin/main`, verify zero open-PR overlap, push `feat/visual-team-orchestrator`, and open Pull Request (never auto-merge)**

```bash
git fetch origin main
gh pr list --state open
git push -u origin feat/visual-team-orchestrator
gh pr create --title "feat(orchestrator): visual multi-agent team DAG builder, parallel streaming, and checkpoint resume" --body "..."
```

- [ ] **Step 4: Verify all GitHub Actions CI checks (including CodeQL) pass green and share PR URL artifact with Beer for manual review and merge.**
