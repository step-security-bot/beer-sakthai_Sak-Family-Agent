# GitHub Actions & CI/CD Analytics Deep-Dive Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Conduct an exhaustive analytics audit and optimization across all 190 GitHub Actions workflows in `.github/workflows/`, reconcile auto-merge policies to strict manual review, implement path filters and shared runner caching, achieve 100% Harden-Runner coverage, implement `sak ci audit` CLI, and publish a comprehensive CI/CD analytics report.

**Architecture:** Monorepo Python core package (`personas/*/cli/ci.py` and `personas/sakthai/ci/`) exposing the `sak ci audit` engine and CLI command across all 6 personas; YAML workflow enhancements with StepSecurity Harden-Runner injection, path-filtering, and runner caching; deprecation of obsolete/redundant PR bots and conversion of auto-merge triggers to safe `ready-for-beer` labeling.

**Tech Stack:** Python 3.11+, Click, PyYAML, GitHub Actions, StepSecurity Harden-Runner, uv, pytest, Ruff, Mypy, Bandit, Zizmor.

**Spec:** [User Decisions from /grill-me session](docs/superpowers/plans/2026-11-29-github-actions-analytics-and-optimization.md)

## Global Constraints

- Test coverage floor: $\ge 96.0\%$ strictly enforced (`--cov-fail-under=96`).
- Persona parity: 100% byte-for-byte parity across all 6 personas (`sakthai`, `sakking`, `saksee`, `saksit`, `saktan`, `sakjules`).
- Auto-merge prohibition: Never merge PRs automatically or enable `gh pr merge --auto`. All PRs require Beer's manual review and merge.
- Line length: 100 characters max for Python (Ruff).
- Security: Zero Bandit warnings, 100% pinned action references (immutable commit SHAs).

## Review Focus

- Workflow YAML syntax valid and parseable by PyYAML and Actionlint.
- Top-level and job-level concurrency maintained; no race conditions on writes.
- Path filters on PR workflows do not accidentally skip required branch status checks.
- Zero auto-merge commands or actions remaining in active workflows.
- `sak ci audit` runs cleanly in both JSON and human-readable formats with zero network requirement.

---

### Task 1: CI Audit Engine & `sak ci audit` CLI Command

**Files:**
- Create: `personas/sakthai/ci/__init__.py`
- Create: `personas/sakthai/ci/audit.py`
- Create: `personas/sakthai/cli/ci.py`
- Modify: `personas/sakthai/cli/__init__.py`
- Test: `tests/test_cli_ci.py`
- Test: `tests/test_ci_audit.py`

**Interfaces:**
- Consumes: `Path(".github/workflows")` YAML definitions.
- Produces: `WorkflowAuditReport`, `audit_workflows(repo_root: Path) -> WorkflowAuditReport`, `ci_cmd` Click group with `audit` subcommand.

- [ ] **Step 1: Write failing tests for CI audit engine and CLI**

Write `tests/test_ci_audit.py` and `tests/test_cli_ci.py` testing workflow parsing, concurrency detection, Harden-Runner checking, auto-merge rule checking, and CLI output (`--json`, `--strict`).

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run pytest tests/test_ci_audit.py tests/test_cli_ci.py`
Expected: FAIL (modules not found)

- [ ] **Step 3: Implement `WorkflowAuditReport` and `audit_workflows` in `personas/sakthai/ci/audit.py`**

Parse workflow files, check `on:` triggers, concurrency groups, StepSecurity `harden-runner`, unpinned action SHAs, caching steps, and auto-merge actions. Calculate an overall health score.

- [ ] **Step 4: Implement Click command `sak ci audit` in `personas/sakthai/cli/ci.py` and register in `personas/sakthai/cli/__init__.py`**

Support `--json`, `--report <path>`, and `--strict` (exit code 1 if health score < threshold or forbidden auto-merge present).

- [ ] **Step 5: Run tests and verify they pass**

Run: `uv run pytest tests/test_ci_audit.py tests/test_cli_ci.py`
Expected: PASS

- [ ] **Step 6: Sync to all 6 personas and verify parity**

Run: `python3 scripts/sync_personas.py`
Run: `python3 scripts/sync_personas.py --check`

- [ ] **Step 7: Commit**

```bash
git add personas/ tests/test_cli_ci.py tests/test_ci_audit.py
git commit -m "feat(ci): implement sak ci audit command and workflow audit engine"
```

---

### Task 2: Publish CI/CD Analytics Audit Report (`docs/ci-cd-analytics.md`)

**Files:**
- Create: `docs/ci-cd-analytics.md`
- Modify: `docs/_Sidebar.md`
- Modify: `docs/Home.md`

**Interfaces:**
- Consumes: Output from `sak ci audit --report docs/ci-cd-analytics.md` and manual taxonomy breakdown.
- Produces: 190-workflow analytics breakdown, PR runner queue contention analysis, bottleneck diagnostics, and Mermaid PR workflow pipeline architecture.

- [ ] **Step 1: Generate workflow telemetry and inventory data**

Run `uv run sakthai ci audit --json` and inspect the structured output.

- [ ] **Step 2: Author `docs/ci-cd-analytics.md`**

Include:
- Executive Summary & Fleet Health Grade.
- Event Trigger Distribution (PR: 45, Schedule: 33, Push: 27, Workflow Dispatch: 166).
- Runner Contention & Bottleneck Deep-Dive (identifying redundant jobs, matrix multipliers).
- Complete 190-Workflow Catalog Table (Path, Trigger, Concurrency, Harden-Runner, Cache, Recommendations).
- Visual Mermaid architecture of PR verification stages (Preflight -> Lint -> Security -> Test -> Build).
- Action Plan & Optimization Roadmaps.

- [ ] **Step 3: Update `docs/_Sidebar.md` and `docs/Home.md` navigation**

Link `docs/ci-cd-analytics.md` under Tier 6 (🛡️ Security, CI/CD & Governance).
Run `uv run sakthai wiki lint` to verify link integrity.

- [ ] **Step 4: Commit**

```bash
git add docs/ci-cd-analytics.md docs/_Sidebar.md docs/Home.md
git commit -m "docs(ci): publish comprehensive CI/CD analytics audit report"
```

---

### Task 3: Auto-Merge Policy Reconciliation to "Ready for Beer Review"

**Files:**
- Modify: `.github/workflows/dependabot-auto-merge.yml`
- Modify: `.github/workflows/dependabot-auto-merge-cli.yml`
- Modify: `.github/workflows/dependabot-automerge.yml`
- Modify: `.github/workflows/enable-automerge-dependabot.yml`
- Modify: `.github/workflows/auto-merge-bot.yml`
- Modify: `.github/workflows/automerge-pr.yml`
- Modify: `.github/workflows/merge-pr-action.yml`
- Modify: `.github/workflows/merge-pr.yml`
- Modify: `.github/workflows/self-approve.yml`
- Modify: `scripts/audit_repo_security.py`
- Modify: `tests/test_workflow_cache_hygiene.py`

**Interfaces:**
- Consumes: Auto-merge workflow files.
- Produces: Workflows that validate PRs and label them `ready-for-beer` instead of merging; `audit_repo_security.py` assertion that 0 workflows execute auto-merges.

- [ ] **Step 1: Write test asserting zero active auto-merge actions**

Add test in `tests/test_workflow_cache_hygiene.py` checking that no workflow runs `gh pr merge` or uses auto-merge actions (`merge-dependabot`, `automerge`, `auto-merge-bot`, `merge-pr-action`).

- [ ] **Step 2: Run test to observe failure on existing auto-merge files**

Run: `uv run pytest tests/test_workflow_cache_hygiene.py -k test_no_auto_merge_actions`
Expected: FAIL

- [ ] **Step 3: Refactor auto-merge workflows to "Ready for Beer Review"**

Replace auto-merge steps with validation and `gh pr edit "$PR_URL" --add-label "ready-for-beer"` (or commenting with review summary).
For manual-only or redundant merge actions (`merge-pr.yml`, `merge-pr-action.yml`, `self-approve.yml`), replace merge logic with audit verification or disable triggers.

- [ ] **Step 4: Update `scripts/audit_repo_security.py`**

Add active inspection for auto-merge commands/actions to prevent regression.

- [ ] **Step 5: Run tests and verify they pass**

Run: `uv run pytest tests/test_workflow_cache_hygiene.py -k test_no_auto_merge_actions`
Run: `python3 scripts/audit_repo_security.py`
Expected: PASS

- [ ] **Step 6: Commit**

```bash
git add .github/workflows/ scripts/audit_repo_security.py tests/test_workflow_cache_hygiene.py
git commit -m "fix(ci): reconcile auto-merge workflows to ready-for-beer review policy"
```

---

### Task 4: PR Workflow Streamlining, Path Filtering & Redundancy Reduction

**Files:**
- Modify: `.github/workflows/ci.yml`
- Modify: `.github/workflows/apps.yml`
- Modify: `.github/workflows/pylint.yml`
- Modify: `.github/workflows/multi-lint-action.yml`
- Modify: `.github/workflows/pr-lint.yml`
- Modify: `.github/workflows/ossar.yml`
- Modify: `.github/workflows/auto-reviewer-assign.yml`
- Modify: `.github/workflows/add-reviewers.yml`
- Modify: `.github/workflows/autoupdate-branches.yml`
- Modify: `.github/workflows/auto-update-branch.yml`
- Test: `tests/test_workflow_cache_hygiene.py`

**Interfaces:**
- Consumes: 45 PR workflows.
- Produces: Workflows with precise path filters, deduplicated bots, and retired deprecated actions.

- [ ] **Step 1: Write test verifying PR workflow path filtering rules**

Add unit test in `tests/test_workflow_cache_hygiene.py` ensuring targeted workflows have appropriate `paths` or `paths-ignore` filters.

- [ ] **Step 2: Add path filters to `ci.yml` and `apps.yml`**

- In `ci.yml`: Add `paths-ignore` for purely documentation updates (`docs/**`, `*.md`, `assets/**`, `.github/ISSUE_TEMPLATE/**`) so doc edits don't spin up heavy Python 3.11/3.12 test matrices.
- In `apps.yml`: Add `paths` filter for `apps/**`, `package*.json`, `tsconfig*.json` so Python-only edits don't trigger Next.js dashboard builds.

- [ ] **Step 3: Retire deprecated OSSAR & consolidate redundant linters**

- In `ossar.yml`: Add deprecation notice and disable automatic PR triggers (keep `workflow_dispatch` only), as Microsoft retired OSSAR in favor of MSDO/CodeQL.
- In `pylint.yml` and `multi-lint-action.yml`: Add `paths` filter for Python files or coordinate with `ci.yml` to prevent duplicate lint runs.

- [ ] **Step 4: Deduplicate branch updaters and reviewer assigners**

- Consolidate `auto-update-branch.yml` and `autoupdate-branches.yml` so only the hardened version triggers.
- Reconcile `add-reviewers.yml` and `auto-reviewer-assign.yml`.

- [ ] **Step 5: Run tests and verify they pass**

Run: `uv run pytest tests/test_workflow_cache_hygiene.py`
Expected: PASS

- [ ] **Step 6: Commit**

```bash
git add .github/workflows/ tests/test_workflow_cache_hygiene.py
git commit -m "refactor(ci): apply path filters and deduplicate redundant PR workflows"
```

---

### Task 5: 100% Harden-Runner Egress Security & Shared Tool Caching

**Files:**
- Modify: 78 workflows currently lacking Harden-Runner under `.github/workflows/`
- Modify: Test and build workflows to ensure `uv` cache and `npm` cache utilization
- Modify: `scripts/audit_repo_security.py`
- Test: `tests/test_workflow_cache_hygiene.py`

**Interfaces:**
- Consumes: All 190 workflows.
- Produces: 190/190 workflows with StepSecurity Harden-Runner; cached dependencies.

- [ ] **Step 1: Update security audit script to enforce 100% Harden-Runner floor**

Update `scripts/audit_repo_security.py` to assert that `unpinned == 0` and `harden_runner_count == total_workflows` (or report missing files with strict exit code).

- [ ] **Step 2: Inject Harden-Runner across remaining 78 workflows**

Add StepSecurity Harden-Runner step with SHA pin `aebdcf6156ab6691adf63218240e476564a1ed4c # v2.23.0` and `egress-policy: audit` to all jobs in the 78 workflows.

- [ ] **Step 3: Standardize tool & package caching**

Ensure workflows running `uv` use `actions/cache` or `astral-sh/setup-uv` cache features, and workflows running `npm` use `actions/setup-node` caching.

- [ ] **Step 4: Run repo security audit and test suite**

Run: `python3 scripts/audit_repo_security.py`
Expected: 190/190 Harden-Runner, 0 unpinned actions, 0 leaks.
Run: `uv run pytest tests/test_workflow_cache_hygiene.py`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add .github/workflows/ scripts/audit_repo_security.py tests/test_workflow_cache_hygiene.py
git commit -m "sec(ci): achieve 100% harden-runner supply chain coverage and standardize caching"
```

---

### Task 6: Full Verification, Quality Gates & Pull Request Delivery

**Files:**
- Modify: `PLAN.md` (mark Section 31 phases complete)

- [ ] **Step 1: 6-Persona Parity Check**

Run: `python3 scripts/sync_personas.py --check`
Expected: 100% identical source parity across all 6 personas.

- [ ] **Step 2: Static Linters & Type Checking**

Run: `make lint`
Run: `uv run mypy personas/sakthai`
Run: `uv run bandit -c pyproject.toml -r personas/sakthai`
Run: `uv run --with zizmor==1.30.1 zizmor --no-online-audits .github/workflows/`
Expected: Clean, 0 errors, 0 warnings.

- [ ] **Step 3: Run Full Pytest Suite with Coverage Floor**

Run: `make test`
Expected: All tests pass, coverage $\ge 96.0\%$.

- [ ] **Step 4: Update PLAN.md**

Mark Section 31 tasks as complete `[x] 2026-11-29`. Re-read `PLAN.md` to confirm intactness.

- [ ] **Step 5: Push Branch and Open PR (Never Auto-Merge)**

Push branch `feat/github-actions-analytics-and-optimization` to origin.
Open Pull Request using `gh pr create` with `**SakJules · Master of Automation & CI/CD.**` header and detailed change log.
Create actionable URL artifact.
Leave PR open for Beer's review.
