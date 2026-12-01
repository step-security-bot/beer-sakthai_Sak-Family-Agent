# House of Sak — Sak Family Agent

<p align="center">
  <img src="docs/images/house-of-sak-hero.jpg" alt="House of Sak — Sak Family Agent Command Center: Six companion robots collaborating in a high-tech minimalist environment" width="100%">
</p>

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/images/banner-dark.svg">
    <img alt="House of Sak — Sak Family Agent Banner" src="docs/images/banner-light.svg" width="100%">
  </picture>
</p>

---

## ⚡ System Status Bar

<p align="center">
  <a href="https://github.com/beer-sakthai/Sak-Family-Agent/actions/workflows/ci.yml?query=branch%3Amain"><img alt="CI" src="https://github.com/beer-sakthai/Sak-Family-Agent/actions/workflows/ci.yml/badge.svg?branch=main"></a>
  <a href="https://github.com/beer-sakthai/Sak-Family-Agent/actions/workflows/apps.yml?query=branch%3Amain"><img alt="Apps" src="https://github.com/beer-sakthai/Sak-Family-Agent/actions/workflows/apps.yml/badge.svg?branch=main"></a>
  <a href="https://github.com/beer-sakthai/Sak-Family-Agent/actions/workflows/subprojects.yml?query=branch%3Amain"><img alt="Sub-project tests" src="https://github.com/beer-sakthai/Sak-Family-Agent/actions/workflows/subprojects.yml/badge.svg?branch=main"></a>
  <a href="https://github.com/beer-sakthai/Sak-Family-Agent/actions/workflows/pylint.yml?query=branch%3Amain"><img alt="Pylint" src="https://github.com/beer-sakthai/Sak-Family-Agent/actions/workflows/pylint.yml/badge.svg?branch=main"></a>
  <a href="https://github.com/beer-sakthai/Sak-Family-Agent/actions/workflows/multi-lint-action.yml?query=branch%3Amain"><img alt="Multi-Linter" src="https://github.com/beer-sakthai/Sak-Family-Agent/actions/workflows/multi-lint-action.yml/badge.svg?branch=main"></a>
  <a href=".github/workflows/ci.yml"><img alt="Coverage: at least 96%, enforced in CI" src="https://img.shields.io/badge/coverage-%E2%89%A596%25%20enforced-16A34A"></a>
  <br>
  <a href="https://github.com/beer-sakthai/Sak-Family-Agent/actions/workflows/repository-security-quality.yml?query=branch%3Amain"><img alt="Security and quality" src="https://github.com/beer-sakthai/Sak-Family-Agent/actions/workflows/repository-security-quality.yml/badge.svg?branch=main"></a>
  <a href="https://github.com/beer-sakthai/Sak-Family-Agent/actions/workflows/codeql.yml?query=branch%3Amain"><img alt="CodeQL" src="https://github.com/beer-sakthai/Sak-Family-Agent/actions/workflows/codeql.yml/badge.svg?branch=main"></a>
  <a href="https://github.com/beer-sakthai/Sak-Family-Agent/actions/workflows/secret-scan.yml?query=branch%3Amain"><img alt="Secret Scan" src="https://github.com/beer-sakthai/Sak-Family-Agent/actions/workflows/secret-scan.yml/badge.svg?branch=main"></a>
  <a href="https://securityscorecards.dev/viewer/?uri=github.com/beer-sakthai/Sak-Family-Agent"><img alt="OpenSSF Scorecard" src="https://api.securityscorecards.dev/projects/github.com/beer-sakthai/Sak-Family-Agent/badge"></a>
  <a href="https://app.stepsecurity.io"><img alt="StepSecurity" src="https://img.shields.io/badge/StepSecurity-Harden--Runner-blue?logo=security"></a>
  <br>
  <a href="pyproject.toml"><img alt="Package version 2.0.0 — no GitHub Release has been published yet" src="https://img.shields.io/badge/package_version-2.0.0-2563EB"></a>
  <img alt="Python 3.11 | 3.12" src="https://img.shields.io/badge/python-3.11%20%7C%203.12-3776AB?logo=python&amp;logoColor=white">
  <a href="#the-six-personas"><img alt="6 personas" src="https://img.shields.io/badge/personas-6%20online-7C3AED"></a>
  <a href="#the-six-personas"><img alt="463 skills" src="https://img.shields.io/badge/skills-463%20standardized-10B981"></a>
  <a href="#development--verification"><img alt="240 pytest test files + 24 dashboard suites" src="https://img.shields.io/badge/tests-240%20pytest%20files%20%284%2C558%20tests%29%20%2B%2024%20dashboard%20suites-brightgreen"></a>
  <a href="LICENSE"><img alt="License: custom IP license" src="https://img.shields.io/badge/license-custom%20IP%20license-4B5563"></a>
</p>

> **Metrics in this README are generated.** The persona, skill, test-file, and workflow
> counts below come from [`docs/metrics-snapshot.json`](docs/metrics-snapshot.json),
> produced by `scripts/gen_readme_metrics.py`. Refresh them with
> `uv run python scripts/gen_readme_metrics.py`; CI fails when the snapshot is stale.

| Subsystem | Scope / Target | Live Status | Architectural Invariant |
| :--- | :--- | :---: | :--- |
| **Core Loop** | Local-first tool loop (`agent/loop.py`) | `🟢 ACTIVE` | Provider-agnostic retries, preflight & streaming |
| **Personas** | 6 Family Agents (`personas/<name>/`) | `🟢 6/6 ONLINE` | `SakThai` · `SakSee` · `SakJules` · `SakKing` · `SakSit` · `SakTan` |
| **Skills Catalog** | 463 On-Disk Skills (460 overlay + 3 shared) | `🟢 STANDARDIZED`| Structured `Sak<Agent>-<domain>-<topic>` taxonomy |
| **Memory Store** | SQLite per Persona (`~/.sakthai/`) | `🟢 PERSISTENT` | Sharded persistence, Memory Studio & `sakthai memory family` |
| **Interactive TUI** | Live Textual terminal (`sak chat --tui`) | `🟢 LIVE TUI` | Two-phase tool timers & `ConfirmModalScreen` risk gate |
| **Quota Sentinel** | Free-tier rate limiter (`sakthai.agent.quota`) | `🟢 QUOTA SENTINEL` | Sliding window + SQLite PT reset & 3-tier cascade |
| **CLI Output Contract** | Standard envelope, JSON schema & Rainbow UI | `🟢 CONTRACT ENFORCED` | `sak.cli/v1` envelope, exit codes (0/1/2/3/130), `--json`, `-q`, `--no-color` |
| **Test Quality** | 240 pytest files (`tests/`, 4,558 tests) + 24 dashboard suites | `🟢 PASS (≥96%)` | Enforced strict coverage floor (`--cov-fail-under=96`) |
| **Security Gates** | Concentric Guardrails, DLP, Secret Scan, CodeQL & Bandit | `🛡️ ENFORCED` | Safe execution, credential isolation & automated scanning |
| **Model Training & Serving** | LoRA SFT recipes, OpenEnv GRPO RL & Ollama export (`training/`, `sakthai train`) | `🟢 OPERATIONAL` | Offline-first fine-tuning, OpenEnv RL & Ollama local deployment |
| **OpenEnv RL Ecosystem** | 5-Workspace GRPO RL, 8 Catalog Envs, A2A Server & 149 Contract Tests (`sakthai train openenv`) | `🟢 RL INTEGRATED` | Process-isolated `uv run` bridge to `beer-sakthai/openenv-rl-training` |
| **Runtime Gateway** | OpenAI-compatible & REST API (`sakthai.gateway`) | `🟢 RUNTIME READY` | SSE streaming, Team Visualizer, Memory Studio & DLP |
| **Evaluation Framework** | 5-Pillar Persona Readiness & Fleet Audit (`sakthai eval`) | `🟢 5-PILLAR PARITY` | Soul, Skills, Memory, Safety & Audit composite scoring |
| **Optimizer & Graders** | Evaluator-Optimizer Engine & Unified Graders (`sakthai run --optimize`, `eval bench`) | `🟢 INTEGRATED` | Iterative refinement rubrics, CodeGrader & ModelGrader |
| **CI/CD Automation** | StepSecurity, AutoHeal-CI, Daily Dependabot & PR Automations | `⚙️ HARDENED` | Egress audit, daily dependency updates (`interval: "daily"`) & manual user review |

---

## 🚀 SakThai 0.5B Evaluation & 25-Round Self-Improving Training

> **Models**: `Nanthasit/sakthai-context-0.5b-merged-v3` & `Nanthasit/sakthai-context-0.5b-tools-sft-v3`
>
> **Cost Policy**: $0.00 USD (Local CPU/GPU & Free-tier Hugging Face / ZeroGPU)
>
> **Cycle Framework**: Sak 6-Stage Growth Cycle (`💭 Dream ➔ 🌟 Hope ➔ ❤️ Care ➔ 🎉 Joy ➔ 🛡️ Trust ➔ 🚀 Growth`)

### Evaluation Harness (`evaluation_tasks/sakthai_eval/`)
- **Tool-Call Benchmark**: Validates JSON tool argument extraction and exact-match dispatch.
- **Context Benchmark**: Tests long-context retrieval and summarization cohesion.
- **Math Reasoning Dataset**: Prompts require a `<scratchpad>` trace and an exact final numeric answer (for example, the muffin arithmetic check).

### 25-Round Generative AI Self-Improving Loop (planned)
The repository currently ships the evaluation harness and benchmark datasets only.
The loop below is planned work, not implemented behaviour.
1. **Synthetic Generation**: Model produces challenging reasoning and tool-use queries.
2. **Teacher Verification**: Programmatic Python assertions and calculator checks verify intermediate steps.
3. **ORPO / DPO Alignment**: Iterative preference optimization for 25 rounds.
4. **Hub Publication**: Verified weights and evaluation reports pushed to Hugging Face Hub (`hf upload`).

> **Six personas, one shared runtime.**
> House of Sak is a local-first, provider-agnostic AI agent workspace combining a durable SQLite memory store, an extensible tool loop, Model Context Protocol (MCP) support, persona-specific skills, multi-agent coordination, and an interactive Next.js dashboard.
> The ecosystem revolves around the six-stage growth cycle: **Dream → Hope → Care → Joy → Trust → Growth**.
> Read [Beer's Story (`STORY.md`)](./STORY.md) to discover the foundational personal journey, values, and healing behind the House of Sak, then dive into [`HOUSE_OF_SAK.md`](./HOUSE_OF_SAK.md), [`docs/capabilities.md`](docs/capabilities.md), or [`docs/architecture.md`](docs/architecture.md).

---

## What is included

- **SakThai core agent** — Python 3.11+ package with a provider-agnostic tool loop, retries, streaming, usage tracking, dry-run preflight, modern CLI ergonomics (`sak` / `sakthai` entrypoints, slash commands), `sak.cli/v1` envelope output contract with Full Vibrant Spectrum Rainbow UI, and iterative Evaluator-Optimizer engine (`sakthai run --optimize`).
- **Runtime Gateway (OpenAI-Compatible & REST API)** — Built-in multi-threaded HTTP gateway (`sakthai.gateway`, `sakthai gateway`, `scripts/serve_gateway.py`) exposing `/v1/chat/completions` (streaming SSE and non-streaming), `/v1/models`, `/v1/personas`, `/v1/tools/execute`, distributed multi-agent pipeline streaming (`/v1/team/pipelines/stream`), and Memory Shard Studio endpoints (`/v1/memory/shards`, `/v1/memory/facts`, `/v1/memory/preview`) with DataLossGuardrail security, constant-time bearer authentication, and seamless compatibility with Cursor, Claude Code, Aider, and standard OpenAI SDKs.
- **Persistent memory & Memory Shard Studio** — SQLite-backed facts and observations stored under `~/.sakthai`, with semantic search, tagging, consolidation, versioned JSON snapshots ([format](data/README.md)), sharded per-persona databases, and Next.js Memory Shard Studio with prompt injection simulator.
- **Free-Tier Quota Sentinel & Adaptive Rate Limiter** — Sliding window in-memory rate limiter + Pacific Time midnight SQLite persistence (`~/.sakthai/quota_sentinel.db`), adaptive model cascading (`gemini-4-hydrogen` → `gemini-3.5-flash-lite` → `gemini-decision-1`), and `sakthai quota status` CLI.
- **Interactive TUI & Live Tool Execution Terminal (`sak chat --tui`)** — Full-screen Textual interface featuring two-phase tool logging (`tool_call_start` and `tool_call` with elapsed duration), live running timers, and `ConfirmModalScreen` risk permission gates (`[y]es / [n]o / [a]lways` session caching) for safe operations.
- **Multiple providers** — Anthropic, Google Gemini (**Gemini 4 Neon** flagship default; **Gemini 4 Hydrogen** free-tier fallback via `GEMINI_FREE_ONLY=true`), OpenAI-compatible endpoints, Ollama, gateways, and Hugging Face inference providers.
- **MCP & Remote Servers** — dependency-light stdio server, remote HTTP/SSE client support with Streamable HTTP (`RemoteMCPClient`), resource and prompt exposing, plus discovery, tool allowlisting, and namespaced connections to external MCP servers (including Microsoft 365, Microsoft Learn, and Gemini API Docs).
- **Six personas & resilience architecture** — SakThai, SakSee, SakJules, SakKing, SakSit, and SakTan, each with its own identity, curated skills (463 on-disk skills under the searchable `Sak<Agent>-<domain>-<topic>` taxonomy), default model, memory shard, and multi-tier resilience:
  - *Governance & Routing*: Break-glass Hugging Face Hub protocol (`assert_hf_write_allowed`) and 3-second intent preflight classification.
  - *Performance & Scalability*: 3-tier web scraping escalation (HTTP $\rightarrow$ Headless $\rightarrow$ Stealth) and progressive domain manifest hydration.
  - *Automation & Reliability*: Autonomous CI auto-heal utility (`scripts/ci_auto_heal.py`), guarded algorithmic cloud fallback, and event-driven PR cache lifecycle management (`cache-cleanup.yml`).
- **Team and client workflows** — declarative multi-persona pipelines, Live Multi-Agent Pipeline Visualizer with SVG DAG canvas and SSE token streaming terminal, and ServiceQuoteBot client workspace provisioning.
- **Unified Agent Platform** — core integration subsystems (`sakthai.agent_platform`) for accidental data loss prevention (`DataLossGuardrail`), reactive python dependency manager detection & isolated execution runners (`wrap_with_isolated_runner`), progressive disclosure skills rendering (`render_skills_progressive_summary`), Jules remote task delegation, dual Antigravity/ADK execution engine with model selection presets (`ModelTier`), and Harness AI agent pipeline spec generation.
- **Model Training & Offline Serving (`training/`, `sakthai train`)** — fine-tuning recipes (LoRA/QLoRA for SakThai 7B and coder models), synthetic tool-calling dataset generators (`build_toolcalling_dataset.py`), adapter fidelity evaluation probes (`eval_toolcalling.py`), and Ollama GGUF export generating production `Modelfile`s for 100% offline execution.
- **OpenEnv RL Training & Agentic Alignment (`sakthai train openenv`, `scripts/train/openenv_ecosystem.py`)** — first-class ecosystem bridge to [`beer-sakthai/openenv-rl-training`](https://github.com/beer-sakthai/openenv-rl-training) (auto-discovered via `SAKTHAI_OPENENV_ROOT` or `../openenv-rl-training`), orchestrating 5 independent workspaces for QLoRA SFT, Group Relative Policy Optimization (GRPO) with TRL `environment_factory` and Hugging Face OpenEnv (SimpleGuess, MCP Order/VAT verification, Sandboxed Terminal, BrowserGym MiniWoB++, and 8-environment catalog), A2A protocol server, CPU heuristic policy competitions (`frac_reward_zero_std` reward variance checks), deterministic evaluation manager rubrics, and 149 contract/unit tests.
- **5-Pillar Persona Evaluation Framework (`sakthai eval`)** — comprehensive evaluation across Soul Alignment, Skill Ecosystem Health, Memory Store Integrity, Concentric Safety Compliance, and Composite Fleet Audit (`audit`, `soul`, `skills`, `safety`, `tasks`, `bench`) enforcing parity across all six personas.
- **Repository Task Registry (`sakthai repo`)** — unified declarative task map (`sakthai repo map`) and CLI execution runner (`sakthai repo run <task>`) indexing **10 repository areas** — `scripts`, `eval`, `training`, `dashboard`, `telegram`, `hf`, `infra`, `evolution`, `ci`, and `gateway` — across **52 registered tasks** (registry: `personas/sakthai/cli/repo_registry.py`).
- **Dashboard** — Next.js 16 frontend backed by the SakThai HTTP and Gateway APIs featuring live KPI telemetry, Pipelines tab (SVG DAG visualizer with SSE token terminal), Memory Shard Studio (6-persona SQLite inspector and injection simulator), and Gateway chat playground.
- **Security and quality gates** — concentric guardrails for tools and file access, strict typing, linting, secret scanning, CodeQL, Bandit, Zizmor, and automated tests (240 pytest files, 4,558 tests + 24 dashboard suites, coverage floor ≥ 96%).

---

## The Six Personas

<table>
  <tr>
    <td align="center" valign="top" width="16%"><img src="docs/images/personas/sakthai.svg" width="112" alt="SakThai, the lead: a cyan robot wearing a headset, with a family-hub badge of six linked nodes"><br><b>SakThai</b><br><sub>lead</sub></td>
    <td align="center" valign="top" width="16%"><img src="docs/images/personas/saksee.svg" width="112" alt="SakSee, the web and browser specialist: an amber robot with one wide scanning eye, with a globe badge"><br><b>SakSee</b><br><sub>web &amp; browser</sub></td>
    <td align="center" valign="top" width="16%"><img src="docs/images/personas/sakjules.svg" width="112" alt="SakJules, the GitHub, CI/CD and automation master: a violet robot with a gear antenna, with a branch-and-check badge"><br><b>SakJules</b><br><sub>GitHub &amp; CI/CD</sub></td>
    <td align="center" valign="top" width="16%"><img src="docs/images/personas/sakking.svg" width="112" alt="SakKing, the general assistant and runner: a blue robot wearing a crown, with a lightning-bolt badge"><br><b>SakKing</b><br><sub>assistant &amp; runner</sub></td>
    <td align="center" valign="top" width="16%"><img src="docs/images/personas/saksit.svg" width="112" alt="SakSit, the social and content specialist: a pink robot with a wide smile, with a speech-bubble badge"><br><b>SakSit</b><br><sub>social &amp; content</sub></td>
    <td align="center" valign="top" width="16%"><img src="docs/images/personas/saktan.svg" width="112" alt="SakTan, daily ops and rhythm: a calm emerald robot with a sun antenna, with a clock badge"><br><b>SakTan</b><br><sub>daily ops &amp; rhythm</sub></td>
  </tr>
</table>

| Persona | Role & Domain Specialty | Skills | Default Model |
| :--- | :--- | :---: | :--- |
| **SakThai** (lead) | Main Lead & Hugging Face Master (MLOps, hub, spaces) | **174** skills | `deepseek-ai/DeepSeek-V4.1-Flash` |
| **SakSee** | Web & Browser Specialist (Playwright, scraping, web UI) | **98** skills | `deepseek-ai/DeepSeek-V4.1-Flash` |
| **SakJules** | Master of Automation, GitHub & CI/CD Pipelines | **48** skills | `deepseek-ai/DeepSeek-V4.1-Flash` |
| **SakKing** | General Assistant, Runner & Primary Coder (TDD) | **64** skills | `Qwen/Qwen3-Coder-30B-A3B-Instruct` |
| **SakSit** | Social, Brand & Content Specialist | **50** skills | `deepseek-ai/DeepSeek-V4-Flash` |
| **SakTan** | Daily Ops, Daemon Watchdog & System Rhythm | **26** skills | `sakthai` on local Ollama |

> The six personas collectively host **463 on-disk skills** (460 persona overlays + 3 universal shared skills in `.agents/skills/`) adhering to a standardized frontmatter schema and the searchable `Sak<Agent>-<domain>-<topic>` taxonomy.

Every persona directory (`personas/<name>/`) carries the **6 core working files** — `SOUL.md` (identity, charge system v6, and self-evaluation v9 rubric), `PLAN.md` (v7 task decomposition and routing), `CYCLE.md` (v8 6-stage execution and v9 `CYCLE EVAL: <name>` rubric), `MEMORY.md` (active memory and lessons), `HANDOFF.md` (cross-persona handoff contract), and `BACKPACK.md` (domain toolbelt and skills inventory) — along with `config/config.yaml`, `config/workspace.yaml`, `config/mcp.json`, and its own DSPy/GEPA self-evolution engine (`personas/<name>/evolution/`).

`sakthai run --persona <name>` loads that persona's `SOUL.md`, skills, MCP servers, and memory shard (`~/.sakthai/<name>/memory.db`), and runs on its default model unless you pass `--provider` or `--model`. The first five run through the Hugging Face router and require `HF_TOKEN`. SakTan requires no external API key: it operates locally via Ollama at `127.0.0.1:11434` (configurable via `OLLAMA_HOST`).

### Multi-Agent Coordination & Deputy Chain

Each persona maintains its own isolated memory shard, and `sakthai memory family` reads across all six concurrently. Sibling agents coordinate work through durable handoffs: when SakThai exhausts charge, **SakKing** steps in as first deputy, followed by **SakTan**, then **SakSee**.

---

## Dashboard Overview

The Next.js dashboard in [`apps/sak_agent_dashboard`](apps/sak_agent_dashboard) provides visual telemetry and system management:

**Overview** — run totals, system pulse, and real-time persona cards:

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/dashboard-overview-dark.png">
  <img alt="Dashboard overview with sample data: KPI strip (546 runs, 97.9% success), system pulse cards, and persona cards for SakKing, SakThai and SakSee" src="docs/images/dashboard-overview-light.png">
</picture>

**System** — live snapshot of personas, skills catalog, tools, CLI commands, and test suites:

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/dashboard-system-dark.png">
  <img alt="Dashboard System view: repository totals, the layered architecture from entry points to SQLite, and the six persona cards with their roles, models and skill counts" src="docs/images/dashboard-system-light.png">
</picture>

---

## Architecture

Every entry point shares one unified tool registry, concentric guardrails, and persistent memory store. Detailed architecture documentation is available in [`docs/architecture.md`](docs/architecture.md).

```mermaid
flowchart TD
    subgraph Presentation ["Presentation & UI"]
        DASH["Dashboard<br/>apps/sak_agent_dashboard (Next.js 16)"]
        ENG["Embedded Workflow Engine<br/>workflow_engine/"]
        DASH --- ENG
    end

    subgraph Entrypoints ["Entry Points & APIs"]
        GATEWAY["Runtime Gateway<br/>gateway/server.py (OpenAI /v1)"]
        WEB["Web API<br/>web/server.py (Bearer token)"]
        CLI["CLI Commands<br/>sakthai run · chat · memory · mcp · gateway · repo · train · eval · platform"]
    end

    subgraph Execution ["Execution & Orchestration"]
        LOOP["Agent Loop<br/>agent/loop.py"]
        TEAM["Team Engine & Pipelines<br/>team/engine.py · orchestrator.py"]
        MCP["MCP Server & Client<br/>mcp/server.py (stdio) · mcp/client.py (SSE/HTTP)"]
    end

    subgraph Safety ["Concentric Guardrails"]
        GUARD["Tool Guardrails<br/>agent/guardrails.py (path jailing, shell gate)"]
        SAFE["Data Loss Guardrail<br/>agent_platform/safety.py (HMAC token)"]
    end

    subgraph Capabilities ["Capabilities, Training & Eval"]
        TOOLS["Shared Tool Registry<br/>agent/tools.py"]
        SKILLS["Skills Architecture (463)<br/>personas/*/skills/ · personas/shared/skills/"]
        TRAIN["Model Training & Serving<br/>training/ (LoRA · Ollama GGUF · Datasets)"]
        OPENENV["OpenEnv RL Training<br/>openenv-rl-training (GRPO · 8 Catalog Envs · A2A)"]
        EVAL["5-Pillar Evaluation<br/>evaluation_tasks/ · personas/*/eval.py"]
        EXT["External MCP Servers<br/>remote tools & resources"]
    end

    subgraph Storage ["Persistence (~/.sakthai)"]
        STORE["MemoryStore<br/>memory/store.py (SQLite)"]
        SEARCH["Session Search<br/>memory/session_search.py"]
        FAMILY["Family Merged View<br/>memory/merged.py"]
        HOME[("~/.sakthai/<persona>/memory.db<br/>sessions · audit.log · eval.jsonl")]
    end

    subgraph Providers ["Model Providers"]
        PROV["Anthropic · Google Gemini · Hugging Face Router · OpenAI · Ollama"]
    end

    DASH -- HTTP --> WEB
    DASH -. direct reads .-> HOME
    GATEWAY --> LOOP
    GATEWAY --> GUARD
    WEB --> STORE
    CLI --> LOOP
    CLI --> TEAM
    CLI --> MCP
    CLI --> TRAIN
    CLI --> EVAL
    TRAIN --> OPENENV
    LOOP <--> PROV
    LOOP --> GUARD --> SAFE --> TOOLS
    TEAM --> LOOP
    MCP --> TOOLS
    TRAIN <--> PROV
    OPENENV <--> PROV
    TOOLS <--> EXT
    TOOLS <--> SKILLS
    TOOLS --> STORE
    STORE --> FAMILY --> HOME
    STORE --> SEARCH --> HOME
```

<p align="center">
  <img src="docs/images/training-eval-lab.jpg" alt="House of Sak — AI Model Training, Offline Serving & 5-Pillar Evaluation Laboratory" width="100%">
</p>

---

## 🚪 Runtime Gateway (OpenAI-Compatible & REST API)

House of Sak features a unified, multi-threaded **Runtime Gateway** (`sakthai.gateway`) that exposes an OpenAI-compatible API and comprehensive REST endpoints across all six family personas (`sakthai`, `sakking`, `saksee`, `sakjules`, `saksit`, `saktan`), model tiers, and built-in agent tools.

### Architecture & How It Works

- **Concurrency Without Overhead**: Built directly upon Python's standard library `socketserver.ThreadingHTTPServer` (`RuntimeGatewayServer`). It requires zero external web framework dependencies (no FastAPI or Uvicorn overhead) and delivers immediate, multi-threaded request processing.
- **Dynamic Persona & Model Routing**: The `/v1/chat/completions` endpoint dynamically routes requests to the requested persona's specialized toolset, memory shard, and model preset (e.g. `model: "sakjules"`, `model: "sakthai"`, or tier presets like `model: "gemini-4-neon"`).
- **Streaming Server-Sent Events (SSE)**: Full support for real-time SSE streaming (`stream: true`) returning chunked `chat.completion.chunk` events and concluding with `data: [DONE]`.
- **Tool Execution Interception**: Exposes all registered `BUILTIN_TOOLS` (`learn`, `recall`, `search`, `read_file`, `run_command`, etc.) over `/v1/tools` with structured schemas, allowing external AI systems to invoke local runtime tools safely.

### Security Architecture

The Runtime Gateway enforces rigorous multi-layered defense-in-depth:

1. **Constant-Time Bearer Authentication**: Configured via `--token`, `SAKTHAI_GATEWAY_BEARER_TOKEN`, or persistent memory (`web_auth/bearer_token`). All authentication checks utilize `secrets.compare_digest` to prevent timing attacks. Unauthenticated paths are strictly limited to `/health` and `/v1/health`. With no token configured the gateway fails closed: every other request gets `401`. It also refuses to bind a non-loopback host unless `SAKTHAI_GATEWAY_ALLOW_PUBLIC=1` is set.
2. **Guardrail Enforcement**: Every tool execution via `/v1/tools/execute` passes through the same pre- and post-execution `GuardrailPolicy` as the agent loop and MCP server, plus `DataLossGuardrail.verify_or_halt()` on string inputs and output. Destructive commands (e.g., `rm -rf /`, `DROP TABLE`, `git reset --hard`) are halted with `status: "blocked"`. A block is final: the gateway issues no approval token, so a caller cannot approve its own blocked request.
3. **Filesystem Sandboxing**: File operations (`read_file`) are restricted to allowable roots (`Path.cwd()`, `~/.sakthai`, and `SAKTHAI_READ_ALLOW`). Sensitive system credentials (such as `/etc/shadow` or sensitive keys) are categorically barred.
4. **Shell Execution Opt-In Gate**: Command execution via `run_command` is disabled by default, requiring explicit operator enablement via `SAKTHAI_SHELL_ALLOW=1`.
5. **CORS Enforcement**: Cross-Origin Resource Sharing is controlled via `--cors` / `SAKTHAI_GATEWAY_CORS_ORIGIN` with automatic preflight `OPTIONS` handling.

### Endpoints Reference

| Method | Endpoint | Auth | Purpose |
| :--- | :--- | :---: | :--- |
| `GET` | `/health` · `/v1/health` | Open | Health check, active personas, uptime, and tool counts |
| `GET` | `/v1/models` | Bearer | OpenAI-compatible list of available personas and model tiers |
| `POST` | `/v1/chat/completions` | Bearer | OpenAI chat completions (supports streaming SSE & non-streaming) |
| `GET` | `/v1/personas` | Bearer | Full persona catalog (handles, roles, default models, skills) |
| `GET` | `/v1/personas/<name>` | Bearer | Granular metadata for a specific persona |
| `GET` | `/v1/tools` | Bearer | Registered tools in OpenAI function calling schema format |
| `POST` | `/v1/tools/execute` | Bearer | Execute runtime tools guarded by `DataLossGuardrail` |
| `POST` | `/v1/team/pipelines/stream` | Bearer | SSE streaming pipeline execution with live stage tokens |
| `GET` | `/v1/memory/shards` | Bearer | 6-persona SQLite shard metadata (fact/obs counts, size) |
| `GET` | `/v1/memory/facts` | Bearer | Query persistent facts filtered by persona, kind, or tag |
| `POST` | `/v1/memory/preview` | Bearer | Dry-run prompt injection simulator with system context |
| `GET` | `/api/status` | Bearer | System status and memory health diagnostic |
| `GET` | `/api/saksee/status` | Bearer | SakSee web and dashboard compatibility status |

### Connecting External Clients

Target the gateway from any OpenAI-compatible client, IDE, or tool:

```bash
# Export standard OpenAI environment variables
export OPENAI_BASE_URL="http://localhost:8080/v1"
export OPENAI_API_KEY="$TOKEN"

# Query served models/personas via curl
curl http://localhost:8080/v1/models -H "Authorization: Bearer $OPENAI_API_KEY"

# Stream chat completions from SakJules
curl http://localhost:8080/v1/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $OPENAI_API_KEY" \
  -d '{
    "model": "sakjules",
    "messages": [{"role": "user", "content": "Verify CI status"}],
    "stream": true
  }'
```

Compatible with **Cursor**, **Claude Code**, **Aider**, **OpenCode**, and official **OpenAI SDKs** (Python, TypeScript, Go).

### Gateway CLI Commands

```bash
sakthai gateway serve --port 8080 --token "$TOKEN"          # start the HTTP gateway server
sakthai gateway status --url http://127.0.0.1:8080          # verify health, uptime & personas
sakthai gateway models --url http://127.0.0.1:8080          # list available models and roles
sakthai gateway chat "Audit PR" --model sakjules --stream  # interactive completion via Gateway
```

---

## 🧪 OpenEnv RL Training & Agentic Alignment (`openenv-rl-training`)

`Sak-Family-Agent` natively integrates with its companion training repository, [`beer-sakthai/openenv-rl-training`](https://github.com/beer-sakthai/openenv-rl-training), through the `sakthai train openenv` CLI subgroup and `sakthai repo` task registry.

Because the 5 training workspaces carry distinct pinsets (SFT pins `trl==0.19.1` / `transformers==5.14.1`, whereas RL requires `transformers>=5.2.0` + current `trl` + `openenv==0.4.1`), `Sak-Family-Agent` discovers `openenv-rl-training` automatically via `SAKTHAI_OPENENV_ROOT` (or sibling checkout `../openenv-rl-training`) and executes all workloads in process-isolated `uv run` environments without polluting the core runtime lockfile.

### End-to-End Model Pipeline

```text
[ Data Augmentation (10 Cycles) ] ──> [ SFT (QLoRA 0.5B/1.5B/7B) ] ──> [ Nanthasit/sakthai-context-7b-tools ]
                                                                                   │
                                                                                   ▼
[ Sak-Family-Agent Runtime (Ollama / TGI / HF Router) ] <── [ GRPO + OpenEnv RL (sakthai-context-7b-tools-grpo) ]
```

### What `openenv-rl-training` Can Do Inside `Sak-Family-Agent`

| Workspace | Capabilities & Environments | `Sak-Family-Agent` CLI Entrypoint |
| :--- | :--- | :--- |
| **`sakthai-sft-training/`** | QLoRA SFT trainers (`0.5B`, `1.5B`, `7B`), multilingual embedding trainer (`MultipleNegativesRankingLoss`), 10-cycle augmentation loop, dataset contamination audits, and GPU billing downgrade guardrails. | `sakthai train openenv test --workspace sft` |
| **`openenv-custom-training/`** | TRL `GRPOTrainer(environment_factory=...)` environments: **Tier A** (`SimpleGuessEnv`), **MCP Task Env** (`SakThaiMCPEnvironment` + `MCPTaskEnv` for order lookup & 7% Thai VAT verification), **Tier B Sandboxed Terminal** (`agent_tools/server/sandbox_env.py`), **BrowserGym MiniWoB++** web navigation, and CPU heuristic policy baseline competitions (`evaluate_baselines.py`). | `sakthai train openenv grpo --env mcp`<br/>`sakthai train openenv baselines` |
| **`openenv-multi-catalog-training/`** | Multi-environment GRPO runner across **8 OpenEnv catalog environments** (`echo`, `sudoku`, `coding`, `chat`, `atari`, `openspiel`, `repl`, `sumo`) plus an **A2A Protocol Agent Server** (`/.well-known/agent.json`) exposing all 8 environments as A2A skills. | `sakthai train openenv grpo --env catalog`<br/>`sakthai train openenv a2a --port 9000` |
| **`sakthai-agentic-eval-train/`** | Empirical agentic evaluation harness (`eval_hermes_env.py`, `eval_bench_peft.py` on `sakthai-bench-v3`), Colab/Kaggle T4 notebooks, deterministic **Evaluation Manager Agent** rubric benchmark, and the durable `FINDINGS.md` empirical ledger. | `sakthai train openenv benchmark --json`<br/>`sakthai train openenv test --workspace agentic` |
| **Root Contracts & CI (`149` Tests)** | CPU-only `environment_factory` structural verification (`verify_grpo_contract.py`), BrowserGym contract verification (`test_browsergym_contract.py`), and lightweight CPU stubs (`conftest.py`) allowing all 149 tests across all 5 workspaces to run in `<1s` without GPUs or Docker. | `sakthai train openenv verify`<br/>`sakthai train openenv test` |

### OpenEnv RL CLI Commands

```bash
sakthai train openenv status                               # inspect 5 workspaces & 7 entrypoints (text or --json)
sakthai train openenv verify                               # run CPU environment_factory contract verification
sakthai train openenv test                                 # run all 149 tests across 5 workspaces in one invocation
sakthai train openenv test --workspace custom              # run a single workspace suite (contract|agentic|custom|catalog|sft)
sakthai train openenv baselines                            # run CPU heuristic policy competition & GRPO reward-variance check
sakthai train openenv benchmark --json                     # run deterministic Evaluation Manager Agent rubric benchmark
sakthai train openenv grpo --env mcp --dry-run             # launch or dry-run GRPO training (simple|mcp|agent_tools|browsergym|multi|catalog)
sakthai train openenv a2a --port 9000 --dry-run            # launch or dry-run the 8-catalog OpenEnv A2A protocol server
sakthai repo run openenv-verify                            # run contract verification via declarative repo task registry
sakthai repo run openenv-test                              # run 149-test OpenEnv suite via repo task registry
sakthai repo run openenv-baselines                         # run baseline policy competition via repo task registry
```

---

## Quick Start

### Prerequisites

- Python **3.11 or 3.12** (`requires-python = ">=3.11,<3.13"`)
- [`uv`](https://docs.astral.sh/uv/)
- Node.js **22 or newer** (for the Next.js 16 dashboard)

### Setup & Installation

```bash
cp .env.example .env
# Edit .env with your credentials (ANTHROPIC_API_KEY, HF_TOKEN, etc.)

# Sync the environment. The root pyproject.toml maps the installable package
# directory to personas/sakthai/ ([tool.setuptools] package-dir), so this one
# command provides both the `sakthai` and `sak` console scripts:
uv sync --all-extras --dev
```

> **Note:** `personas/sakthai/pyproject.toml` is a *different* project — `sak-agent-self-evolution`, the DSPy/GEPA self-evolution engine (`packages.find` includes only `evolution*`). Running `pip install -e personas/sakthai` therefore does **not** install the `sak` / `sakthai` CLI. Install from the repository root instead: `uv sync --all-extras --dev` (recommended) or `pip install -e .`.

### Modern Agent CLI Experience (AGY, Claude Code & Gemini CLI Parity)

The repository provides both `sakthai` and the fast alias `sak` as modern agent CLI entrypoints:

- **Interactive Multi-Turn REPL**: Launch the interactive terminal session by simply typing `sak` or `sakthai`:
  ```bash
  sak
  # Displays rich welcome panel, persistent history (~/.sakthai/cli_history), and tab completion
  ```
- **Direct Prompt / Zero-Prefix Execution**: Run tasks immediately without needing the `run` subcommand:
  ```bash
  sak explain the repo architecture
  sak "review latest memory notes" --persona sakking
  sak check ci status --persona sakjules
  ```
- **In-Session Slash Commands & Shell Escapes**:
  - `/persona <name>`: Switch active persona on the fly (`sakthai`, `sakjules`, `sakking`, `saksee`, `saksit`, `saktan`)
  - `/status`: Live model, provider, charge, and memory diagnostics panel
  - `/model <name>` & `/provider <name>`: Switch LLM backend dynamically during conversation
  - `/learn <fact>`: Record persistent memory fact directly into SQLite store
  - `/doctor`: Run instant environment and auth health checks
  - `/tools` & `/skills`: View registered tools and persona skills
  - `/clear` & `/reset`: Clear screen or reset conversation history
  - `!<cmd>`: Execute local shell commands directly from REPL (e.g. `!git status`, `!ls -la`)

### CLI Output Contract & Vibrant Rainbow UI (`sak.cli/v1`)

The `sak` / `sakthai` CLI adheres to a deterministic output contract across all interactive and machine-readable commands:

- **JSON Output Envelope (`--json`)**: All commands support `--json` emitting a validated envelope adhering to schema `https://schemas.sakthai.family/v1/cli-envelope.json`:
  ```json
  {
    "schema": "https://schemas.sakthai.family/v1/cli-envelope.json",
    "ok": true,
    "data": { "status": "ok" },
    "error": null,
    "warnings": []
  }
  ```
- **Quiet Mode (`-q` / `--quiet`)**: Suppresses decorative UI banners and prints machine-readable identifiers or payloads directly.
- **Color Control (`--no-color`)**: Respects `--no-color` or `NO_COLOR=1` environment variables to strip all ANSI escapes cleanly.
- **Vibrant Rainbow Spectrum UI**: In interactive TTY mode, headers and banners illuminate with full 6-stop smooth chromatic rainbow gradients (`#FF5E7E` → `#FFAA40` → `#FFE600` → `#38EF7D` → `#00D2FF` → `#9D50BB`).
- **Standard Exit Codes**:
  - `0`: Success (`EXIT_OK`)
  - `1`: Unhandled failure or fatal runtime error (`EXIT_ERROR`)
  - `2`: Bad invocation or usage syntax (`EXIT_USAGE`)
  - `3`: Subsystem unready or dependency missing (`EXIT_NOT_READY`)
  - `130`: Command interrupted via SIGINT/Ctrl+C (`EXIT_INTERRUPTED`)

### Essential Commands

```bash
sak                                                        # launch modern interactive agent REPL
sak explain docs/architecture.md                           # run instruction directly (zero-prefix)
sakthai status                                             # check environment and runtime health
sakthai doctor --json                                      # comprehensive system diagnostics
sakthai run "summarize docs/architecture.md"               # run default agent instruction
sakthai run "review latest memory" --persona sakking       # run instruction as SakKing
sakthai chat --persona sakthai                             # start interactive chat session (terminal or TUI)
sak chat --tui --persona sakthai                           # start full-screen Textual TUI with live tool timers & risk modal
sakthai quota status                                       # inspect Free-Tier Quota Sentinel limits & Pacific Time resets
sakthai quota status --json                                # dump quota telemetry and remaining model tokens in JSON
sakthai repo map                                           # repository coverage map across all 9 areas
sakthai repo list --area eval                              # list registered tasks for scripts/training/eval
sakthai repo run diagnose-personas --dry-run               # run safe registered script or task
sakthai dashboard dev                                      # start Next.js agent dashboard dev server
sakthai telegram verify                                    # check background VM Telegram agents
sakthai train list                                         # list fine-tuning runs and dataset recipes
sakthai train dataset --synthetic-tools                    # generate synthetic tool-calling dataset
sakthai train sft --recipe toolcalling                     # launch LoRA SFT training job
sakthai train eval                                         # evaluate adapter tool-calling fidelity
sakthai train export                                       # merge LoRA weights & generate Ollama Modelfile
sakthai train deploy                                       # dry-run or deploy Hugging Face endpoint
sakthai train openenv status                               # check openenv-rl-training 5-workspace readiness
sakthai train openenv verify                               # verify OpenEnv RL environment_factory contracts on CPU
sakthai train openenv test                                 # run all 149 openenv-rl-training tests on CPU
sakthai train openenv baselines                            # run heuristic policy competition & GRPO variance check
sakthai train openenv benchmark --json                     # run deterministic Evaluation Manager Agent rubric benchmark
sakthai train openenv grpo --env mcp --dry-run             # launch or dry-run OpenEnv GRPO RL training
sakthai eval tasks                                         # inspect lm-eval task datasets and rows
sakthai eval personas                                      # verify all 6 personas contracts & rubrics
sakthai eval audit                                         # 5-pillar composite fleet audit (grades S/A/B/C/F)
sakthai eval soul                                          # verify identity & soul adherence across fleet
sakthai eval skills                                        # audit skill frontmatter schema & tags
sakthai eval safety                                        # check concentric guardrails & path jailing
sakthai eval tools --bench                                 # dynamic tool evaluation & telemetry benchmarks
sakthai eval bench                                         # run batch evaluation tasks with Code/ModelGraders
sakthai eval summary --all-personas                        # aggregate runtime evals across all shards
sakthai run "implement feature" --optimize                 # run bounded Evaluator-Optimizer refinement loop
sakthai lead stats                                         # display service quoting & MRR metrics
sakthai memory family --tag deputy-chain                   # search family-wide memory notes
sakthai mcp                                                # launch stdio MCP server (default serve)
sakthai mcp list                                           # list configured external MCP servers
sakthai mcp ping [name]                                    # ping configured MCP servers
sakthai mcp tools                                          # list tools exposed by external MCP servers
sakthai gateway serve --port 8080                          # start OpenAI-compatible Runtime Gateway
sakthai gateway status                                     # check Gateway liveness and active personas
sakthai gateway models                                     # list 6 personas & model presets served by Gateway
sakthai gateway chat "Hello" --model sakjules --stream     # stream chat completion via Gateway
agent-workflow list                                        # list registered durable agent workflows
```

### Run the Dashboard

```bash
# Start Next.js dashboard and Python API concurrently:
make dashboard-dev

# Run standalone dashboard:
cd apps/sak_agent_dashboard && npm ci && npm run dev
```

---

## Repository Layout

```text
personas/sakthai/              Canonical installable Python package (agent, cli, cycle, memory, mcp, team, web)
personas/<name>/               Persona overlays, skills (460 on-disk), evolution, and configurations
personas/shared/               Shared skills (3), shared config, and the canonical model roster
apps/sak_agent_dashboard/      Next.js 16 dashboard with embedded workflow engine (workflow_engine/)
training/                      LoRA fine-tuning recipes, synthetic dataset generators, and Ollama serving
evaluation_tasks/              Evaluation benchmarks, soul-following datasets, and scoring harnesses
services/servicequotebot/      Production quote generation, price book, and lead tracking service
services/teams-copilot-mcp/    Microsoft Teams Copilot MCP server
services/inference-endpoint/   Standalone inference endpoint deployment assets
infra/                         Infrastructure definitions, Docker sandboxes, and cloud configs
automation/n8n/                n8n workflow exports for event-driven automation
dataset-cards/                 Hugging Face dataset cards (sakthai-combined-v7 and friends)
data/                          Sample memory and coverage data ([format](data/README.md))
scripts/                       Repository maintenance, portfolio health, wiki sync, and diagnosis tooling
product/                       Product plans, decisions, and session notes
references/                    Reference contracts (A2UI security, anti-gaming safeguards, tool-RAG boundary)
schemas/                       Machine-readable schemas (inter-agent handoff)
security/                      Security hardening implementation plans
assets/                        Dataset templates
bin/                           Small operator binaries
.specify/                      Spec-Kit constitution, architectural memory, and multi-agent presets
tests/                         Pytest suite (240 files, 4,558 tests; coverage floor ≥ 96% across Python 3.11 & 3.12)
docs/                          Architecture, capabilities, operations, marketplace catalog, wiki, ADR, plans, and guides
.github/workflows/             188 GitHub Actions workflow definitions (8 are compiled gh-aw agentic workflows)
```

> **The `library/` directory no longer exists.** It was superseded by `personas/shared/skills/` (the universal shared skill set).

---

## Development & Verification

Install dependencies and run validation checks:

```bash
uv sync --all-extras --dev
make test                                      # run full pytest suite (enforces >=96% coverage)
cd apps/sak_agent_dashboard && npm test        # run dashboard Vitest suite (24 suites, Vitest 5)
make lint                                      # run Ruff linter & formatter checks
uv run mypy personas/sakthai                   # run strict type checker
uv run bandit -c pyproject.toml -r personas/sakthai  # run security vulnerability scanner
uv run pytest tests/test_persona_structure_parity.py tests/test_repo_hygiene.py
uv run python scripts/gen_readme_metrics.py            # refresh docs/metrics-snapshot.json
uv run python scripts/gen_readme_metrics.py --check    # fail if the snapshot is stale
```

Additional repository tooling:

```bash
make compose-personas                          # build composed skill trees
make sync-personas                             # mirror the canonical package into the five persona copies
make export-agent-repos                         # export standalone persona repository snapshots
make contract-types                             # regenerate dashboard API TypeScript types
make system-snapshot                            # regenerate the dashboard System view repo snapshot
uv run python scripts/diagnose_personas.py     # offline validation of all six personas
```

---

## Contributing: The Canonical Package & Persona Duplication

**Read this before editing Python under `personas/`.**

Only `personas/sakthai/` is installed and executed. The root `pyproject.toml`
maps it explicitly:

```toml
[tool.setuptools]
package-dir = {"sakthai" = "personas/sakthai"}
```

The other five persona directories (`sakking`, `saksee`, `sakjules`, `saksit`,
`saktan`) each carry a **full copy of the same package tree** — the same 131
Python modules under `agent/`, `cli/`, `memory/`, `mcp/`, `gateway/`,
`agent_platform/`, and so on. Only three files are content-pinned by CI
(`agent/guardrails.py`, `web/server.py`, `agent/eval.py`), so a change to any
other module in `personas/sakthai/` **will not fail CI** if it is not mirrored.

| Task | Command |
| :--- | :--- |
| Check whether the five copies have drifted | `python scripts/sync_personas.py --check` |
| Mirror canonical → the five copies | `make sync-personas` |
| See the decision and options | [`docs/adr/ADR-0001-persona-package-duplication.md`](docs/adr/ADR-0001-persona-package-duplication.md) |

Per-persona content — `SOUL.md`, `skills/`, `config/`, `evolution/` — is
genuinely unique and is *not* duplication; do not sync it. The durable fix is
to move the package code onto the same generate-don't-duplicate model already
used for skills (`scripts/compose_persona.py` + `make compose-personas`); that
migration is tracked in ADR-0001 and the improvement plan under
[`docs/superpowers/plans/`](docs/superpowers/plans/).

---

## Recent Activity & Governance

<!--START_SECTION:activity-->
| Where to look | What it holds |
| :--- | :--- |
| [`CHANGELOG.md`](CHANGELOG.md) | Keep-a-Changelog history for the v2 rewrite. **Note:** it self-declares as lagging the repository — the six-persona layout, memory sharding, guardrail hardening, and the dashboard API are tracked in `PLAN.md` and the dated audits under `docs/` instead. |
| [`docs/superpowers/plans/`](docs/superpowers/plans/) | 15 dated implementation plans (whole-repo refactor, README synchronisation, workflow and cache optimisation, agent resilience, unified agent integration). |
| [`docs/superpowers/specs/`](docs/superpowers/specs/) | 16 design specifications that the plans above implement. |
| [`docs/adr/`](docs/adr/) | Architecture decision records — currently ADR-0001 on the six-persona package duplication. |
| [`PLAN.md`](PLAN.md) | The repository-wide status table and milestone tracker. |
| [`docs/audits/test-coverage-audit-2026-09-01.md`](docs/audits/test-coverage-audit-2026-09-01.md) | The most recent measured coverage audit: **96.21%** branch coverage, 191 uncovered statements, 156 partial branches. |
<!--END_SECTION:activity-->

> **No GitHub Release has been published for this repository yet.** The package version is `2.0.0` (root `pyproject.toml`); release notes are tracked in [`CHANGELOG.md`](CHANGELOG.md).

---

## Security and Privacy

Do not commit API keys, refresh tokens, memory databases, or client data. Use `.env` for local credentials.

- **Guardrail Execution**: `run_command` requires `SAKTHAI_SHELL_ALLOW`. Child processes do not inherit credentials. `read_file` is strictly jailed to allowable paths.
- **Local Web API**: Binds exclusively to loopback by default; all endpoints require bearer tokens.
- **Continuous Secret Scanning**: `gitleaks`, `Bandit`, `CodeQL`, and OpenSSF Scorecard enforce zero credential leakage on every commit and PR.

Vulnerabilities should be reported according to [`SECURITY.md`](SECURITY.md).

---

## Pull Request & Governance Protocol

To maintain rock-solid reliability, security, and human-in-the-loop oversight across the House of Sak:

1. **Maintainer Review & Manual Merge Only**: Automated agent merges via `gh pr merge`, auto-merge bots, or fast-forward triggers are strictly prohibited. Every Pull Request must be left open for maintainer review and manual merge by Beer (`beer-sakthai`).
2. **Quality Gates & Preflight Checklist**:
   - Pytest test suite with strict coverage floor ($\ge 96\%$).
   - Ruff linting, formatting, and import sorting (`make lint`).
   - Mypy static type verification on core (`uv run mypy personas/sakthai`).
   - Bandit security vulnerability scanning (`uv run bandit -c pyproject.toml -r personas/sakthai`).
   - GitHub Actions workflow static analysis (`zizmor`).
3. **Hardened Supply Chain**: All GitHub Actions are pinned to full immutable 40-character commit SHAs and secured via [StepSecurity Harden-Runner](https://stepsecurity.io) with outbound network egress filtering (`block` / `audit`).

---

## License

This repository is **not open-source software**. It is distributed under the [House of Sak Intellectual Property License](LICENSE), copyright © 2026 Beer (`beer-sakthai`). Viewing and personal, non-commercial study are permitted; commercial use, redistribution, modification, deployment, and machine-learning training require explicit written permission.
