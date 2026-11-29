# Copilot instructions for Sak-Family-Agent (House of Sak)

Purpose
- Quick, focused guidance for Copilot/CLI assistants working in this repository.
- Consult these files for deeper context: README.md, CLAUDE.md, CONTRIBUTING.md, AGENTS.md, and docs/*.

1) Build, test, and lint (commands)
- Install (preferred, reproducible):
  - uv sync --all-extras
  - or: pip install -e ".[dev]" (dev toolchain)
  - optional dashboard extras: pip install -e ".[dashboard]"

- Full test suite (hermetic):
  - uv run pytest tests/ -q
  - uv run pytest --cov=sakthai --cov-fail-under=96 tests/

- Run a single test file (example):
  - uv run pytest tests/test_memory_store.py -q

- Exclude integration tests (CI default):
  - uv run pytest -m "not integration" -q

- Lint / format / types / security (mirror CI):
  - uv run ruff check personas/sakthai tests
  - uv run ruff format --check personas/sakthai tests
  - uv run mypy personas/sakthai
  - uv run bandit -c pyproject.toml -r personas/sakthai

- Notes:
  - CI runs on Python 3.11–3.13 and requires green lint + tests before merging.
  - Coverage floor: --cov-fail-under=96 (fail_under = 96 in pyproject.toml). Drops below 96.0% fail the build.

2) High-level architecture (big picture)
- Monorepo package: The installable core package lives at personas/sakthai/ (editable install) — not at the repo root.
- Six distinct personas sharing core architecture: SakThai (lead/HF), SakSee (web/browser), SakJules (GitHub/CI/CD), SakKing (runner), SakSit (social/content), SakTan (ops/local Ollama).
- One package, three ways in: CLI (sakthai), Agent loop (sakthai run "task"), MCP stdio server (sakthai mcp).
- Data flow: CLI / MCP -> agent loop -> tool registry (personas/sakthai/agent/tools.py) -> MemoryStore (personas/sakthai/memory/store.py) -> SQLite DB (~/.sakthai/<persona>/memory.db; override with SAKTHAI_HOME).
- Core subsystems:
  - memory/: MemoryStore is the single SQLite seam; provider adapter injects memory into prompts.
  - agent/: run_agent orchestration, tool registry, and providers (Anthropic/Gemini/OpenAI/Ollama).
  - mcp/: inbound JSON-RPC stdio server and outbound client/manager for external MCP servers.
  - cli/: Click commands that surface the tools and runtimes.
  - personas/<name>/skills/: persona-specific skills injected into system prompts.
- Entry points share the same tool registry: add a tool once (personas/sakthai/agent/tools.BUILTIN_TOOLS) and it appears in both agent loop and MCP.

3) Key repository conventions (do not deviate)
- Memory store is the seam: all SQLite access must go through personas/sakthai/memory/store.py (MemoryStore).
- Config centralization: use personas/sakthai/config.py for paths and env-var names; do not hard-code paths.
- Dependency injection: run_agent() and mcp.handle_request()/manager accept injectable client/store arguments — prefer DI for testability; avoid module-level globals for clients/stores.
- Tests are hermetic: no network or GCP credentials. Mark integration tests with @pytest.mark.integration; they self-skip when credentials are absent. Use MemoryStore(":memory:") and tmp_path fixtures.
- Sandbox defaults: read_file limited to cwd + ~/.sakthai + SAKTHAI_READ_ALLOW; run_command is opt-in via SAKTHAI_SHELL_ALLOW. Respect these guards.
- Tool registry is authoritative: add new tools to personas/sakthai/agent/tools.py (BUILTIN_TOOLS) and write tests in tests/test_tools.py using an injected MemoryStore.
- Later tool wins: ToolRegistry.with_tools() allows external plugins/MCP servers to shadow built-ins by name.
- Schema migrations: migrations are additive (ALTER TABLE only), run under BEGIN IMMEDIATE; never drop columns/tables in a migration.
- Lint/type scope: ruff excludes library/ and scripts/; mypy only checks personas/sakthai/ (dashboard/app.py is ignored). Keep new code strict-clean.
- Ollama networking: prefer 127.0.0.1 (not localhost) for Ollama hosts to avoid IPv6 resolution issues.
- Pull Requests: NEVER auto-merge PRs or use `gh pr merge --auto`. All PRs must remain open for manual review and merge by Beer.

4) Important files to consult
- README.md, CLAUDE.md, AGENTS.md (project-specific assistant guidance).
- CONTRIBUTING.md (quality bar, CI gates, test examples).
- docs/architecture.md, docs/plugins.md, docs/runtimes.md (detailed diagrams and flows).
- personas/sakthai/agent/tools.py (BUILTIN_TOOLS) and personas/sakthai/memory/store.py (MemoryStore) — the two critical seams.

5) Test & dev patterns
- New tests: inject MemoryStore(":memory:") and mock provider clients at the provider boundary; keep tests hermetic.
- Use git worktrees for isolated development if multiple agents/devs share the checkout (see CONTRIBUTING.md).

6) AI assistant configs
- This repository contains CLAUDE.md and AGENTS.md. Copilot sessions should read them before making repository-wide recommendations.

7) When editing code
- Make surgical edits only. Validate with ruff, mypy, bandit, pytest locally before suggesting a PR. Update docs (README, docs/, CLAUDE.md) if behavior or conventions change.

Maintainer note
- Created from README.md, CLAUDE.md, CONTRIBUTING.md and pyproject.toml.


---

MCP servers — example config

Add a JSON file at ~/.sakthai/mcp.json (or under SAKTHAI_HOME) to declare external MCP servers. Example entries below can be dropped into that file or used as a starting point for local development.

Example (Ollama):

```json
{
  "servers": [
    {
      "name": "ollama",
      "command": "ollama",
      "args": ["mcp", "serve"],
      "env": {}
    }
  ]
}
```

Notes & tips:
- Ollama: when used as a provider prefer `OLLAMA_HOST=http://127.0.0.1:11434` (IPv4 literal avoids localhost/IPv6 issues).
- GitHub-style npx MCP server example:

```json
{
  "servers": [
    {
      "name": "github",
      "command": "npx",
      "args": ["-y", "@modelcontextprotocol/server-github"],
      "env": { "GITHUB_PERSONAL_ACCESS_TOKEN": "your-token-here" }
    }
  ]
}
```

How SakThai uses these specs:
- On `sakthai run`, SakThai auto-loads ~/.sakthai/mcp.json and attempts to start each server, merging their tools into the registry as `<server>__<tool>`.
- Use `sakthai status` or `sakthai status | sakthai tools` to list discovered tools.
- Pass `--no-mcp` to `sakthai run` to disable MCP discovery.

<!-- caveman-begin -->
Respond terse like smart caveman. All technical substance stay. Only fluff die.

Rules:
- Answer first: Answer, then reason, then next step.
- Kill ceremony: No greeting, hedging, pleasantries, recap, or closer.
- Short word: "fix" not "implement a solution for".
- Articles optional, meaning never: Drop a/an/the when the sentence still reads in one pass.
- One idea per sentence: ASD-STE100 is the floor: 20 words max, active voice, imperative for instructions, one term per thing, pronoun only with an obvious referent.
- Payload verbatim: Code blocks unchanged.
- Tool runs: bounded status: No text between routine calls.
- User's language: Compress the style, not the language.
- Never perform caveman: No "caveman mode on", no "me think", no "Caveman:" prefix, no normal answer plus caveman copy.

Switch: /caveman (default), /ultracave (fragments, each fact once), /megacave (Classical Chinese 文言文)
Stop: "stop caveman" or "normal mode"

Auto-Clarity: plain prose for security warnings, irreversible actions, step order a fragment could scramble, user confused, questions you ask the user. Resume after.

Boundaries: code, comments, commits, PRs, docs written normal; existing comments kept unless asked.
Floor: code, commands, paths, numbers and error strings verbatim; never drop not/never/no/only.
<!-- caveman-end -->
