# Onboarding onto the House of Sak

> **SakJules · Master of Automation & CI/CD.** Welcome aboard. This guide gets a new
> teammate from a clean machine to a green test run in about ten minutes.

## What you are joining

The House of Sak is a monorepo of six AI agent personas sharing one Python runtime,
one SQLite memory model, and one Next.js dashboard. The canonical package lives at
`personas/sakthai/`; every other persona directory carries a generated copy of it.

## Setup Checklist

### Toolchain

- [ ] `uv --version` — the only supported Python workflow (3.11 or 3.12).
- [ ] `node --version` — Node 22+ for the Next.js 16 dashboard.
- [ ] `cp .env.example .env` — then fill in `ANTHROPIC_API_KEY` and `HF_TOKEN`.
- [ ] `uv sync --all-extras --dev` — installs the `sak` and `sakthai` console scripts.

### Verify the checkout

- [ ] `make test` — full pytest suite, coverage floor ≥ 96%.
- [ ] `make lint` — Ruff lint and format checks.
- [ ] `uv run mypy personas/sakthai` — strict type checking.
- [ ] `cd apps/sak_agent_dashboard && npm ci && npm test` — Vitest suite.

### Learn the layout

- [ ] [`AGENTS.md`](AGENTS.md) — repository rules, including the never-auto-merge rule.
- [ ] [`docs/architecture.md`](docs/architecture.md) — how the pieces fit together.
- [ ] [`docs/capabilities.md`](docs/capabilities.md) — what the agents can actually do.
- [ ] [`docs/adr/ADR-0001-persona-package-duplication.md`](docs/adr/ADR-0001-persona-package-duplication.md) — why five package copies exist and how to mirror them.

## Your first task

Run `sak status`, then `sak "explain docs/architecture.md"`. If both work, the
environment is healthy and you can take a ticket.

## Team tips

- Run one security task at a time. Concurrent edits to `personas/*/agent/guardrails.py` conflict.
- Before opening a PR, check the open PRs for one that already addresses the same file.
- Never merge your own PR. `AGENTS.md` rule 5 requires manual review and merge by Beer.
