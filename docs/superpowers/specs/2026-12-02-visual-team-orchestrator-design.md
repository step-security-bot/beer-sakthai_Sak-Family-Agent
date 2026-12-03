# Visual Multi-Agent Team & Workflow Orchestrator — Design Specification

**Date:** 2026-12-02  
**Author:** SakJules · Master of Automation & CI/CD  
**Status:** Ready for Approval (Builder Check Completed)  
**Target Branch:** `feat/visual-team-orchestrator`  

---

## 1. Intent & Why

The Sak Agent Dashboard currently has a single-agent terminal runner (`RunnerDrawer.tsx`) and a read-only preset pipeline viewer (`TeamPipelineVisualizer.tsx`). Today, `TeamPipelineVisualizer` only knows hardcoded presets (which have drifted from Python's canonical `BUILTIN_PIPELINES`), fails whenever the Runtime Gateway (`:8080`) is offline, cannot compose or customize multi-agent DAGs, ignores `parallel_group` in Gateway execution, and loses all intermediate step outputs on failure.

This project upgrades the **Pipelines** tab and the shared Python `sakthai.team` + Runtime Gateway + CLI stack into an interactive, fail-closed secure, zero-cost-safe **Visual Multi-Agent Team & Workflow Orchestrator**. Users can compose custom stage-based DAG pipelines, inspect fan-out/fan-in lanes, run safe `$0.00` `--dry-run` preflights, stream live execution across Gateway or local CLI fallback (or Demo simulation on Vercel), and resume/retry failed runs from any step without re-running completed upstream stages.

---

## 2. Goals, Non-Goals & Anti-Goals

### Goals
1. **Shared Python Core (`personas/sakthai/team/`):** Single source of truth for custom pipeline persistence (`~/.sakthai/pipelines/`), DAG topological validation & parallel execution, `--dry-run` preflight simulation, structured event streaming, and run checkpointing/resume (`~/.sakthai/team_runs/`).
2. **Runtime Gateway & CLI Parity:** Expose pipeline CRUD, validation, run history, streaming execution, and step-level resume on both the Runtime Gateway (`/v1/team/*`) and CLI (`sakthai team save/validate/delete/run/resume/runs`).
3. **Resilient, Fail-Closed Next.js API Layer:** Gateway-first proxy with automatic local CLI fallback when `:8080` is offline, fail-closed Bearer token auth (`503` if unset, `401` on constant-time mismatch, matching `/api/gateway/runner`), and open simulated dry-run playback in Demo/Hosted (Vercel) mode.
4. **Interactive DAG Canvas & Builder UI:** Upgrade `TeamPipelineVisualizer.tsx` with a lightweight, zero-heavy-dependency interactive stage/lane DAG canvas, built-in "Clone & Customize", "New Pipeline" composer, YAML/JSON import/export, `--dry-run` toggle defaulted **ON**, a `sessionStorage` Bearer Token unlock control, live node telemetry, and a Run History + "Retry from Step" inspector.
5. **Security & CodeQL Zero-Alert Posture:** Strict slug/run-ID allow-lists, canonical path boundary containment inside `SAKTHAI_HOME`, `DataLossGuardrail` hard-block + secret redaction on saved specs/checkpoints, sanitized subprocess environment allow-list, and immutable built-in pipelines.

### Non-Goals
- **No React Flow / heavy third-party graph engine:** Canvas uses native React + CSS grid/SVG connectors to keep bundle size small and tests fast.
- **No arbitrary conditional `if/else` routing or sub-pipeline recursion:** Scope is strictly directed acyclic stage/lane graphs (`depends_on` + `parallel_group`).
- **No merging `workflow_engine` SQLite tables into `sakthai.team`:** `WorkflowRuns.tsx` remains untouched and independent.
- **No auto-merging PRs or modifying persona SOUL prompts.**

### Anti-Goals (Failure Conditions)
- Accidentally burning paid LLM tokens on first click (`--dry-run` **must** default to ON in the dashboard UI).
- Exposing unauthenticated local subprocess execution or `~/.sakthai/pipelines/` writes on `0.0.0.0:3000`.
- Allowing path traversal via pipeline names or run IDs (CodeQL `js/path-injection` or Python path escape).
- Breaking existing `GatewayTeamOrchestrator.stream_pipeline` event contracts or persona package parity across `personas/*`, or dropping below the 96% Python coverage floor.

---

## 3. Architectural Approaches Considered

| Approach | Summary | Trade-offs | Decision |
|---|---|---|---|
| **A. Shared Python Core + Thin Gateway/CLI/Next.js Adapters** | All pipeline storage, DAG validation/scheduling, parallel execution, dry-run, redaction/guardrails, and JSON checkpointing live in `personas/sakthai/team/`. Gateway and CLI invoke the same core; Next.js proxies Gateway → falls back to Python CLI → Demo dry-run simulation. | Single source of truth across CLI, Gateway, and Dashboard; zero duplicated DAG/guardrail logic. Requires `make sync-personas` and maintaining $\ge 96\%$ pytest coverage. | **Selected** |
| **B. Dashboard-Owned Orchestrator (TypeScript)** | Store pipelines and run DAG scheduling in Next.js API routes, spawning one `uv run sakthai run` per step. | Minimal Python diff, but duplicates DAG/checkpoint/redaction logic, breaks CLI `sakthai team resume` parity, and pays cold Python startup per node. | Rejected |
| **C. Unify into `workflow_engine` SQLite** | Move `sakthai.team` onto `apps/sak_agent_dashboard/workflow_engine`'s SQLite schema. | Couples the installable `sakthai` package to the dashboard subproject and expands blast radius across `WorkflowRuns`. | Rejected |

---

## 4. Detailed Design

### 4.1 Data Models (`personas/sakthai/team/models.py`)

Extend existing dataclasses backward-compatibly (all new fields have defaults so existing callers and `BUILTIN_PIPELINES` continue working unchanged):

- `PipelineStep`:
  - Existing: `name`, `persona`, `prompt_template`, `with_skills=()`, `output_key=""`, `max_iterations=8`, `model=None`, `provider=None`, `parallel_group=None`
  - New:
    - `depends_on: tuple[str, ...] = ()` — explicit upstream step names required before this step can run.
    - `continue_on_error: bool = False` — when `True`, failure of this step records an error in context without aborting unrelated downstream stages.
- `PipelineDefinition`:
  - Existing: `name`, `description`, `steps`, `version="1.0"`
  - New:
    - `source: str = "builtin"` (`"builtin"` | `"custom"`) — indicates immutability in UI/API.
    - `fail_fast: bool = True` — stops downstream dependent stages when an upstream step fails (unless that step has `continue_on_error=True`).
- `PipelineValidationResult`:
  - `valid: bool`, `errors: list[str]`, `warnings: list[str]`, `stages: list[list[str]]` (resolved topological execution waves), `resolved_dependencies: dict[str, list[str]]`.
- `RunCheckpoint`:
  - `run_id: str`, `pipeline_name: str`, `task: str`, `dry_run: bool`, `resumed_from: str | None`, `status: str` (`"running" | "completed" | "failed" | "aborted"`), `started_at: str` (ISO-8601 UTC), `updated_at: str`, `total_duration_ms: float`, `total_tokens: int`, `context: dict[str, str]`, `steps: list[dict[str, Any]]`, `pipeline_snapshot: dict[str, Any]`.

### 4.2 Validation & DAG Topological Scheduler (`personas/sakthai/team/dag.py`)

New dedicated module keeping `engine.py` clean and modular:

1. **Slug, Step & Persona Validation:**
   - Pipeline name: `^[a-z0-9][a-z0-9_-]{0,63}$`
   - Step name: `^[a-zA-Z0-9][a-zA-Z0-9_-]{0,63}$` (unique within pipeline)
   - Persona: must be in `{"sakthai", "sakking", "saksee", "sakjules", "saksit", "saktan"}`
   - `max_iterations`: integer `1 <= max_iterations <= 50`
   - Maximum steps per pipeline: `20`
2. **Unambiguous Per-Step Dependency Normalization (Builder Call — Resolved):**
   - To avoid surprising Wave-0 collapse when a user clones a legacy built-in and sets `depends_on` on one step, `resolve_dependencies(steps)` normalizes every step individually:
     - First, compute legacy consecutive `parallel_group` stages (steps sharing a consecutive non-empty `parallel_group` belong to the same legacy stage; all others form a 1-step stage).
     - For each step:
       - If `step.depends_on` is non-empty: use `step.depends_on` directly (**explicit `depends_on` always takes precedence** over `parallel_group` ordering).
       - If `step.depends_on` is empty: the step implicitly depends on all steps in the immediately preceding legacy stage (or `()` if it is in Stage 0). Steps in the same consecutive `parallel_group` share the same upstream stage and do not depend on each other.
   - Run Kahn's topological sort on the normalized dependency graph to compute deterministic execution waves (`list[list[PipelineStep]]`), detecting missing references, self-dependencies, and cycles (`Circular dependency detected involving: ...`).
   - Legacy `BUILTIN_PIPELINES` (including `parallel-deep-dive`) produce exact expected waves (`[research || architecture] -> [synthesis] -> [ops_audit]`).
   - In the UI Builder, clicking **Clone & Customize** auto-materializes explicit `depends_on` from the resolved legacy dependencies so users see and edit exact edges clearly.
3. **Template Variable Static Check:**
   - Parse `{var}` placeholders in `step.prompt_template` via `string.Formatter().parse()`.
   - Available variables for a step are `{"task"}` plus `output_key` of all transitive ancestor steps.
   - Malformed format strings produce a validation **error**; unknown or forward-referenced placeholders produce a validation **warning** surfaced in CLI, API, and Builder UI.

### 4.3 Custom Pipeline Registry (`personas/sakthai/team/registry.py`)

Manages custom pipelines persisted under `<SAKTHAI_HOME>/pipelines/`:

- **Directory Resolution:** `SAKTHAI_HOME` env var or `~/.sakthai`. Resolved via `Path(...).resolve()`.
- **File Naming & Path Security:**
  - Only slugs matching `SAFE_SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{0,63}$")` are accepted.
  - Stored as `<pipelines_dir>/<slug>.json` (YAML supported on read/import via `yaml.safe_load` and exported via `yaml.safe_dump`).
  - Boundary check: `target.resolve().is_relative_to(pipelines_dir.resolve())` before any read/write/delete.
  - **Built-in Immutability:** `save_custom_pipeline` and `delete_custom_pipeline` reject any name in `BUILTIN_PIPELINES` with `ValueError` (`"Cannot modify built-in pipeline '<name>'. Clone it under a new name instead."`).
- **Guardrail & Redaction on Save (Builder Call — Resolved):**
  - Redact secrets (`redact_secrets` from `sakthai.config`) from `description` and each step's `prompt_template`.
  - Run `DataLossGuardrail().verify_or_halt(...)` across every step's `prompt_template`. **Hard-block (`403` / `status: "blocked"`) without echoing a self-approvable token** (matching `gateway/router.py:handle_tools_execute`) so reusable pipeline templates cannot store weaponized destructive shell/SQL payloads.
- **Public API:**
  - `list_all_pipelines(home=None) -> list[PipelineDefinition]` — canonical 5 built-ins (`source="builtin"`) followed by sorted custom pipelines (`source="custom"`).
  - `get_pipeline_by_name(name, home=None) -> PipelineDefinition` — checks built-ins first, then custom registry.
  - `save_custom_pipeline(data, *, home=None) -> PipelineDefinition` — validates schema + DAG + guardrails, writes atomically (`tmp` + `os.replace`).
  - `delete_custom_pipeline(name, *, home=None) -> bool` — deletes custom spec; rejects built-ins.
  - `serialize_pipeline(defn) -> dict[str, Any]` — canonical JSON dict including all step fields, `source`, `fail_fast`, `stages`, and `resolved_dependencies`.

### 4.4 Checkpoint Store & Step Resume (`personas/sakthai/team/checkpoints.py`)

Manages run history under `<SAKTHAI_HOME>/team_runs/`:

- **Run ID Format:** `teamrun-<10-hex>` validated by `SAFE_RUN_ID_RE = re.compile(r"^teamrun-[a-f0-9]{8,16}$")` + `is_relative_to` boundary check.
- **Secret Redaction & Bounds:** All persisted `output`, `error`, and `context` values pass through `redact_secrets` and truncate at `MAX_CHECKPOINT_STEP_CHARS = 32_000`.
- **Retention Cap:** Keep at most the 100 most recent run files (pruning oldest on new run creation).
- **Atomic Writes:** Write to `.tmp` and `os.replace` after every wave/step transition so interrupted runs preserve all completed upstream steps.
- **Resume Semantics (`prepare_resume_context(checkpoint, from_step=None)`):**
  - Creates a new child `run_id` with `resumed_from: parent_run_id` so historical run audit trails stay immutable.
  - If `from_step` is omitted: re-runs from the first non-completed (`failed`/`pending`/`skipped`) step and all its transitive dependents.
  - If `from_step` is specified: marks `from_step` and all transitive downstream steps for re-execution, while reusing cached `completed` upstream step outputs in `context`.

### 4.5 Backward-Compatible Event-Streaming Engine (`personas/sakthai/team/engine.py` & `gateway.py`)

Unify streaming execution so **both** `GatewayTeamOrchestrator.stream_pipeline(...)` and `sakthai team run/resume --stream-events` emit the exact same event schema while staying **100% backward-compatible** with `tests/test_team_gateway_coverage.py` (Builder Call — Resolved):

| Event Name | Payload Fields | Compatibility Notes |
|---|---|---|
| `pipeline_start` | `ok: true`, `run_id`, `pipeline`, `description`, `task`, `dry_run`, `resumed_from?`, `total_steps`, `stages`, `steps` | Existing fields preserved; `dry_run`, `resumed_from`, `stages` additive |
| `step_skipped` | `run_id`, `step_index`, `step_name`, `persona`, `output_key`, `reason` (`"cached_from_checkpoint"` \| `"upstream_failed"`), `output?` | Only emitted when resuming from checkpoint or skipping downstream of failure |
| `step_start` | `run_id`, `step_index`, `step_name`, `persona`, `output_key`, `parallel_group`, `depends_on`, `wave_index`, `input_prompt` | `wave_index` & `depends_on` embedded directly (no extra `wave_start` event breaking sequence assertions) |
| `step_token` | `run_id`, `step_index`, `step_name`, `token` | Unchanged |
| `step_complete` | `run_id`, `step_index`, `step_name`, `persona`, `output_key`, `status: "completed"`, `dispatch_mode`, `duration_ms`, `tokens`, `output` | Existing fields preserved; `tokens` additive |
| `step_failed` | `run_id`, `step_index`, `step_name`, `persona`, `error`, `duration_ms`, `continue_on_error` | Preserves existing `step_failed` name |
| `pipeline_complete` | `ok`, `run_id`, `pipeline`, `task`, `status`, `dry_run`, `resumed_from?`, `failed_step?`, `error?`, `steps_completed`, `steps`, `final_output`, `total_duration_ms`, `total_tokens` | Preserves `ok`, `failed_step`, `error`, and `steps[].dispatch_mode` |
| `pipeline_error` | `ok: false`, `status: "error"`, `error` | Unchanged |

- **Parallel Wave Streaming:** Within a concurrent wave (`len(wave) > 1`), worker threads push step events onto a `queue.Queue` drained by the generator thread in real time (bounded `ThreadPoolExecutor(max_workers=4)`), while single-step waves run inline with identical ordering to today.
- **Dry-Run Mode (`dry_run=True`):** Never invokes any LLM provider (`$0.00` spend guaranteed). Interpolates prompts with deterministic synthetic outputs (`[DRY-RUN] Simulated output from <persona> for step '<name>'`), executes full wave scheduling, persists a `dry_run: true` checkpoint, and streams `step_start` → `step_token` → `step_complete` events.

### 4.6 Runtime Gateway & CLI Endpoints

**Runtime Gateway (`personas/sakthai/gateway/server.py` & `router.py`):**
- `GET /v1/team/pipelines` — lists canonical built-in + custom pipelines with full step definitions, `source`, `fail_fast`, `stages`, and `resolved_dependencies`.
- `POST /v1/team/pipelines/save` — validates & saves a custom pipeline (200 on save, 400 on validation error, 403 on built-in overwrite or guardrail block).
- `POST /v1/team/pipelines/validate` — dry-validates a pipeline spec (waves, errors, warnings) without saving.
- `DELETE /v1/team/pipelines/<name>` — deletes a custom pipeline (403 on built-in, 404 if absent).
- `POST /v1/team/pipelines/stream` (and `GET` backward-compat) — accepts `{ pipeline, task, dry_run?, resume_run_id?, from_step? }`, streams SSE events.
- `GET /v1/team/runs` — lists recent persisted run checkpoints (`?limit=25`).
- `GET /v1/team/runs/<run_id>` — returns full checkpoint detail (400 on invalid run ID, 404 if absent).

**CLI (`personas/sakthai/cli/team.py`):**
- `sakthai team list [--json]` — lists built-ins + custom pipelines (with `[custom]` badge).
- `sakthai team validate <name_or_path> [--json]` — validates DAG waves, cycles, and template vars.
- `sakthai team save <file_or_stdin> [--json]` — validates + saves a custom pipeline through `registry.save_custom_pipeline` (also serves as the offline local write adapter for Next.js so zero guardrail/redaction logic is duplicated in TypeScript!).
- `sakthai team delete <name> [--json]` — deletes a custom pipeline through `registry.delete_custom_pipeline`.
- `sakthai team run <pipeline> <task> [--dry-run] [--stream-events] [--verbose] [--json]` — supports zero-cost dry-run and structured NDJSON event streaming (`{"event": "...", ...}`) for Next.js local fallback.
- `sakthai team resume <run_id> [--from-step <step>] [--dry-run] [--stream-events] [--json]` — resumes a persisted checkpoint reusing cached upstream outputs.
- `sakthai team runs [--id <run_id>] [--limit 20] [--json]` — lists or inspects persisted run checkpoints.

### 4.7 Next.js Dashboard API Routes (`apps/sak_agent_dashboard/src/app/api/gateway/team/`)

**Shared Auth & Subprocess Helper (`apps/sak_agent_dashboard/src/lib/team-api.ts`):**
- **Fail-Closed Auth Gate (User Confirmed):** Shared helper `requireOrchestratorAuth(request)` matching `/api/gateway/runner/route.ts`:
  - Reads `SAKTHAI_RUNNER_SECRET || SAKTHAI_RUNNER_TOKEN || SAKTHAI_API_TOKEN`.
  - If unset: returns `503` (`"Orchestrator authentication is not configured."`).
  - If Bearer token does not match via `crypto.timingSafeEqual`: returns `401` (`"Unauthorized: Missing or invalid authorization token."`).
  - **Demo Exception:** When running in explicit Demo/Hosted dry-run mode (neither Gateway reachable nor local monorepo present, and `dry_run !== false`), simulated dry-run playback and built-in pipeline listing work without requiring a secret so Vercel previews stay interactive.
- **Sanitized Subprocess Env:** Reuses the exact allow-list env filter from `runner/route.ts` and `shell: false` for all local `uv run sakthai team ...` invocations.
- **Async FS & Boundary Containment:** Uses `fs.promises` (zero `JS-PERF-003` warnings), strict `SAFE_SLUG_RE` / `SAFE_RUN_ID_RE`, and `path.resolve` prefix checks inside `SAKTHAI_HOME`.

**Routes:**
1. **`GET/POST/DELETE /api/gateway/team`** (`route.ts`):
   - `GET`: Proxies to Gateway `GET /v1/team/pipelines`; if offline and local repo/home exists, runs `uv run sakthai team list --json` (or reads built-ins + `~/.sakthai/pipelines/*.json`); if hosted/Demo without local runtime, returns canonical 5 `BUILTIN_PIPELINES` with `mode: "demo"`.
   - `POST` (actions: `"save"` | `"validate"` | `"run"`): Enforces `requireOrchestratorAuth`; proxies to Gateway (`/v1/team/pipelines/save`, `/validate`, or `/v1/team/pipelines`); if offline and local repo exists, delegates via `uv run sakthai team save - --json` (piping JSON over stdin, zero temp file injection) or `validate`.
   - `DELETE ?name=<slug>`: Enforces `requireOrchestratorAuth`; validates slug; proxies to Gateway `DELETE /v1/team/pipelines/<slug>` or falls back to `uv run sakthai team delete <slug> --json`.
2. **`GET/POST /api/gateway/team/stream`** (`stream/route.ts`):
   - Checks Demo/Hosted dry-run eligibility first if explicitly requested in Demo mode without a configured local/gateway runtime; otherwise enforces `requireOrchestratorAuth` (fail-closed `503`/`401`).
   - Validates `pipeline` slug, `resume_run_id` (if set), `from_step`, and `task`.
   - **Tier 1 (Gateway Online):** Proxies to `${baseUrl}/v1/team/pipelines/stream` (3s connect timeout).
   - **Tier 2 (Local Monorepo Fallback):** Spawns `uv run sakthai team run` (or `resume`) with `--stream-events` (plus `--dry-run` if enabled), `shell: false`, translating each NDJSON line into SSE `event: <name>\ndata: <json>\n\n`, with idempotent `safeClose()` and client `abort` → `SIGTERM`.
   - **Tier 3 (Hosted/Demo Simulation):** When neither Gateway nor local repo is available and `dry_run !== false`, streams a deterministic simulated dry-run SSE sequence; if `dry_run === false`, emits a clear `pipeline_error`.
3. **`GET /api/gateway/team/runs`** (`runs/route.ts`):
   - Enforces `requireOrchestratorAuth` (since persisted checkpoints contain task prompts and outputs).
   - `?id=<run_id>` validates `SAFE_RUN_ID_RE` and fetches single checkpoint; otherwise lists recent runs (`?limit=25`).
   - Gateway-first (`/v1/team/runs`), falling back to `uv run sakthai team runs --json`.

### 4.8 Frontend Architecture (`apps/sak_agent_dashboard/src/components/`)

Modular subcomponents under `apps/sak_agent_dashboard/src/components/pipelines/`:

1. **`types.ts` & `dag-utils.ts`**:
   - Canonical 5 fallback `BUILTIN_PIPELINES` (`feature-delivery`, `code-review`, `research-brief`, `daily-sync`, `parallel-deep-dive`) matching `personas/sakthai/team/builtin_pipelines.py` exactly (Builder Call — Resolved).
   - Pure client-side dependency normalizer, Kahn's wave layout calculator, cycle detector, and `{var}` validator mirroring `personas/sakthai/team/dag.py`.
   - JSON & simple YAML import/export helpers.
2. **`PipelineDagCanvas.tsx`**:
   - Renders execution waves as horizontal columns; multi-step waves render stacked cards inside a labeled `Parallel Lane` box with SVG fan-out / fan-in connectors between waves.
   - Node cards show persona badge, step name, `output_key` pill, live status badge (`idle` / `cached` / `running` / `completed` / `failed` / `skipped`), `duration_ms`, token count, expandable output preview, and a **"Retry from here"** action button after run completion/failure.
3. **`PipelineBuilderModal.tsx`**:
   - Supports **New Pipeline**, **Edit Custom Pipeline**, and **Clone & Customize** (auto-materializing `depends_on` when cloning built-ins).
   - Step editor: add/remove/reorder steps, select persona (6 personas), edit `name`, `output_key`, `parallel_group`, `depends_on` checkboxes, `max_iterations`, `continue_on_error`, and `prompt_template` with clickable `{task}` / `{output_key}` variable chips.
   - Live validation banner (errors block save; warnings highlight unresolved variables) + YAML/JSON import/export controls.
4. **`RunHistoryPanel.tsx`**:
   - Collapsible run history drawer/panel powered by `GET /api/gateway/team/runs` showing `run_id`, pipeline name, `dry_run` badge, status, duration, and timestamp.
   - Selecting a run loads its step states & outputs onto the DAG canvas for inspection or **"Retry from Step"**.
5. **`TeamPipelineVisualizer.tsx`** (Orchestrator shell):
   - Keeps accessible heading (`"Live Multi-Agent Pipeline & DAG Visualizer"`) and `"Execution Task Prompt:"` label; updates CTA to reflect Dry-Run toggle (`"Run Dry-Run Preflight"` when Dry-Run ON, `"Execute Live Pipeline"` when toggled OFF).
   - Loads pipelines from `GET /api/gateway/team` on mount (falling back to canonical 5 built-ins).
   - Includes a compact **Auth Token Unlock** control (stored in `sessionStorage` under `sakthai_orchestrator_token`, never `localStorage`, sent as `Authorization: Bearer <token>` on `/api/gateway/team*` calls, with a clear status indicator when 401/503 is received).
   - Adds prominent **Dry-Run (`$0.00 Preflight`)** toggle defaulted **ON**, execution mode badge (`Gateway` / `Local CLI` / `Demo Sim`), **New** / **Clone** / **Edit** / **Delete** controls, **Run History** toggle, and **Abort** button.

---

## 5. Verification & Testing Strategy

- **Python Unit & Integration Tests (`tests/`):**
  - `tests/test_team_dag.py`: per-step normalization, mixed `depends_on` + `parallel_group`, Kahn's wave sorting, cycle detection, invalid personas/slugs, template variable validation.
  - `tests/test_team_registry.py`: custom pipeline CRUD, atomic writes, path traversal rejection, built-in immutability, secret redaction, `DataLossGuardrail` hard-block.
  - `tests/test_team_checkpoints.py`: checkpoint persistence, secret redaction, 100-run retention pruning, `prepare_resume_context`, CLI `save`/`validate`/`delete`/`run --dry-run --stream-events`/`resume`/`runs`.
  - Extend `tests/test_gateway_team_stream.py` & `tests/test_gateway_server.py`: parallel wave streaming, dry-run SSE, `/v1/team/pipelines/save`, `/validate`, `DELETE /v1/team/pipelines/<name>`, `/v1/team/runs`.
  - Keep `tests/test_team_gateway_coverage.py` passing 100% unmodified.
  - Run `make sync-personas`, `make lint`, `uv run mypy personas/sakthai`, `uv run bandit -c pyproject.toml -r personas/sakthai`, and `make test` ($\ge 96.0\%$ coverage floor).
- **Dashboard Vitest & Build Verification (`apps/sak_agent_dashboard/`):**
  - Update `src/tests/pipeline_visualizer.test.tsx` to align with canonical 5 `BUILTIN_PIPELINES`, fail-closed auth test cases, and Dry-Run-default-ON CTA.
  - Add `src/tests/team-orchestrator.test.tsx`: DAG wave layout & cycle detection, Builder modal create/clone/validate/export, `sessionStorage` Bearer token auth flow, Dry-Run default ON, Run History loading, "Retry from Step" dispatch, API route Gateway-first / CLI fallback / Demo fallback / fail-closed 503 & 401 / path traversal rejection.
  - Run `npm test`, `npm run lint` (0 errors, 0 warnings), `npm run build`, and `npm run test:workflows`.

---

## 6. Left to the Builder

- Exact Tailwind utility classes, spacing, and subtle animations (matching existing `cyberpunk.css` / `globals.css` theme tokens: `bg-panel`, `bg-canvas`, `border-line`, `text-hue-*`).
- Minor helper factoring inside `personas/sakthai/team/` and `apps/sak_agent_dashboard/src/components/pipelines/`.
- Exact copy for dry-run simulated step messages in Demo mode.
