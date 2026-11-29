# 📊 GitHub Actions CI/CD Analytics & Fleet Optimization Deep-Dive

> **House of Sak Automation & CI/CD Master Document**
> 
> - **Fleet Status:** 190 Audited Workflows across `.github/workflows/`
> - **Overall Health Score:** 47.68%
> - **Harden-Runner Coverage:** 112/190 (58.9%)
> - **Auto-Merge Policy Status:** 9 Violations Identified (Beer Manual Merge Mandate)

---

## 1. Executive Summary

The House of Sak repository maintains a rich, highly autonomous fleet of **190 GitHub Actions workflows**. These pipelines govern everything from Python core test matrices, multi-agent evaluation benchmarks, Next.js frontend previews, and Hugging Face Hub synchronization, to supply-chain security scanners and automated bot orchestrations.

While this ecosystem delivers extraordinary automation capabilities, our exhaustive audit revealed significant queue contention, redundant execution triggers, and supply-chain policy drift.

### Key Audit Metrics

| Metric | Value | Analysis |
|---|---|---|
| **Total Workflows** | `190` | Complete YAML workflow fleet in `.github/workflows/` |
| **Pull Request Gated** | `49` | Workflows triggering on PR events (Opened, Synchronize, Reopened) |
| **Scheduled Cron Jobs** | `33` | Periodic background operations (hourly, daily, weekly) |
| **Push Triggers** | `27` | Continuous integration on commits to `main` |
| **Manual Dispatch** | `166` | On-demand operator-triggered workflows |
| **StepSecurity Coverage** | `112/190` | Egress network monitoring & supply-chain defense |
| **Auto-Merge Violations** | `9` | Workflows containing legacy auto-merge actions or `gh pr merge` |

---

## 2. The 5 Major CI/CD Bottlenecks

### 🚨 Bottleneck 1: Pull Request Queue Contention
Currently, **49 separate workflows** spin up concurrently whenever a pull request is opened or synchronized. On standard GitHub-hosted runners with concurrent runner limits, this creates:
- Massive job queue starvation where essential fast-feedback checks (e.g. `ci.yml` linting) must wait for lower-priority bots.
- GitHub API token rate limiting (`HTTP 403 / 429`) as dozens of workflows simultaneously query PR metadata.
- Redundant matrix evaluations across unimpacted subsystems.

### 🎯 Bottleneck 2: Missing Path Filters on Heavy Pipelines
- `ci.yml` previously lacked `paths-ignore` for documentation and markdown assets, forcing a 5-minute multi-version Python test matrix run for simple typo fixes.
- `apps.yml` lacked strict `paths` filtering, building the Next.js frontend even when changes were confined purely to `personas/sakthai/` or `tests/`.

### 🔄 Bottleneck 3: Duplicate & Overlapping Bot Operations
Multiple workflows perform identical or overlapping tasks:
- **Branch Updating:** `auto-update-branch.yml` vs `autoupdate-branches.yml` vs `update-pr-branches-from-main.yml`.
- **Reviewer Assignment:** `add-reviewers.yml` vs `auto-reviewer-assign.yml` vs `auto-assign.yml`.
- **Linting:** `pylint.yml`, `multi-lint-action.yml`, `pr-lint.yml`, and `misspell-review.yml` redundantly checking files already covered by `make lint` in `ci.yml`.

### 🛡️ Bottleneck 4: Auto-Merge Policy Reconciliation
Repository rules explicitly state: **"Never merge pull requests automatically — even if all GitHub Actions workflows pass. All pull requests must remain open for Beer's review and manual merge."**
Nine workflows contained legacy auto-merge logic (`gh pr merge`, `fastify/github-action-merge-dependabot`, `casassg/auto-merge-bot`, etc.). These must be refactored into **Ready for Beer Review** verifiers that validate changes and apply labels without executing merges.

### 🔒 Bottleneck 5: Supply Chain Egress Gaps
78 workflows lacked StepSecurity Harden-Runner, leaving outbound network calls unmonitored and vulnerable to supply-chain tampering.

---

## 3. Optimized PR Pipeline Architecture

```mermaid
flowchart TD
    subgraph PR_Event["Pull Request Event (opened, synchronize)"]
        PR["PR Created / Updated"]
    end

    subgraph Preflight["Stage 1: Preflight & Path Gating"]
        Gating{"Path Filter Evaluator"}
        Harden["StepSecurity Harden-Runner"]
    end

    subgraph Targeted_Pipelines["Stage 2: Targeted Subsystem Verification"]
        PyCI["Python Core CI (ci.yml)<br/>Ruff · Mypy · Bandit · Pytest"]
        AppCI["Dashboard CI (apps.yml)<br/>Next.js · TypeScript · Vitest"]
        WikiCI["Wiki CI (wiki-sync.yml)<br/>Gollum · Link Integrity"]
    end

    subgraph Security_Gate["Stage 3: Security & Governance"]
        CodeQL["CodeQL Security Scan"]
        SecAudit["Repo Security Audit"]
    end

    subgraph Beer_Gate["Stage 4: Ready for Beer Manual Review"]
        Label["Apply label: ready-for-beer"]
        BeerReview{"Beer Review & Manual Merge"}
    end

    PR --> Harden --> Gating
    Gating -->|"personas/**, tests/**"| PyCI
    Gating -->|"apps/**"| AppCI
    Gating -->|"docs/**"| WikiCI
    PyCI & AppCI & WikiCI --> Security_Gate
    Security_Gate --> Label --> BeerReview
```

---

## 4. Complete 190-Workflow Inventory

| # | Workflow File | Triggers | Concurrency Group | Harden-Runner | Health Status |
|---|---|---|---|---|---|
| 1 | `actionlint-review.yml` | `pull_request`, `workflow_dispatch` | `${{ github.workflow }}-${{ github.event.pull_request.number || github.ref }}` | ✅ Enforced | ✅ Clean |
| 2 | `actions-ai.yml` | `workflow_dispatch` | `${{ github.workflow }}-${{ github.ref }}` | ✅ Enforced | ✅ Clean |
| 3 | `actions-usage-audit.yml` | `workflow_dispatch` | `${{ github.workflow }}-${{ github.ref }}` | ⚠️ Missing | 🟡 Needs Egress |
| 4 | `actions-version-updater.yml` | `workflow_dispatch` | `${{ github.workflow }}-${{ github.ref }}` | ⚠️ Missing | 🟡 Needs Egress |
| 5 | `add-badges.yml` | `workflow_dispatch` | `${{ github.workflow }}-${{ github.ref }}` | ⚠️ Missing | 🟡 Needs Egress |
| 6 | `add-reviewers.yml` | `pull_request`, `workflow_dispatch` | `${{ github.workflow }}-${{ github.event.pull_request.number || github.ref }}` | ✅ Enforced | ✅ Clean |
| 7 | `agent-self-evolution.yml` | `push`, `pull_request`, `workflow_dispatch` | `agent-self-evolution-${{ github.ref }}` | ⚠️ Missing | 🟡 Needs Egress |
| 8 | `agent-skills-doctor.yml` | `workflow_dispatch` | `${{ github.workflow }}-${{ github.ref }}` | ✅ Enforced | ✅ Clean |
| 9 | `agentic_commands.yml` | `issues`, `issue_comment`, `pull_request`, `pull_request_review_comment`, `discussion`, `discussion_comment` | `agentic-commands-${{ github.event.pull_request.number || github.ref }}` | ⚠️ Missing | 🟡 Needs Egress |
| 10 | `agentics-maintenance.yml` | `schedule`, `workflow_dispatch`, `workflow_call` | `${{ github.workflow }}-${{ github.repository }}` | ⚠️ Missing | 🟡 Needs Egress |
| 11 | `ai-code-guard.yml` | `workflow_dispatch` | `${{ github.workflow }}-${{ github.ref }}` | ⚠️ Missing | 🟡 Needs Egress |
| 12 | `ai-moderator.yml` | `issues`, `issue_comment`, `workflow_dispatch` | `${{ github.workflow }}-${{ github.ref }}` | ✅ Enforced | ✅ Clean |
| 13 | `ai-pr-opener-bot.yml` | `workflow_dispatch` | `${{ github.workflow }}-${{ github.ref }}` | ✅ Enforced | ✅ Clean |
| 14 | `ai-pr-reviewer.yml` | `pull_request`, `workflow_dispatch` | `${{ github.workflow }}-${{ github.ref }}` | ✅ Enforced | ✅ Clean |
| 15 | `anchore-sbom.yml` | `push`, `pull_request`, `workflow_dispatch` | `${{ github.workflow }}-${{ github.event.pull_request.number || github.ref }}` | ✅ Enforced | ✅ Clean |
| 16 | `apps.yml` | `push`, `pull_request` | `apps-${{ github.ref }}` | ✅ Enforced | ✅ Clean |
| 17 | `attest-build-provenance.yml` | `push`, `workflow_dispatch`, `release` | `${{ github.workflow }}-${{ github.ref }}` | ✅ Enforced | ✅ Clean |
| 18 | `auto-assign.yml` | `workflow_dispatch` | `${{ github.workflow }}-${{ github.ref }}` | ⚠️ Missing | 🟡 Needs Egress |
| 19 | `auto-cancel-redundant.yml` | `workflow_dispatch` | `${{ github.workflow }}-${{ github.ref }}` | ⚠️ Missing | 🟡 Needs Egress |
| 20 | `auto-close-fixed-issues.yml` | `pull_request`, `workflow_dispatch` | `${{ github.workflow }}-${{ github.ref }}` | ✅ Enforced | ✅ Clean |
| 21 | `auto-close-issues.yml` | `issues`, `workflow_dispatch` | `${{ github.workflow }}-${{ github.ref }}` | ⚠️ Missing | 🟡 Needs Egress |
| 22 | `auto-contrib-pr.yml` | `workflow_dispatch` | `${{ github.workflow }}-${{ github.ref }}` | ✅ Enforced | ✅ Clean |
| 23 | `auto-issue-bot.yml` | `schedule`, `workflow_dispatch` | `${{ github.workflow }}-${{ github.ref }}` | ✅ Enforced | ✅ Clean |
| 24 | `auto-label-merge-conflicts.yml` | `workflow_dispatch` | `${{ github.workflow }}-${{ github.ref }}` | ✅ Enforced | ✅ Clean |
| 25 | `auto-merge-bot.yml` | `issue_comment`, `pull_request_target`, `workflow_dispatch` | `${{ github.workflow }}-${{ github.event_name }}-${{ github.event.pull_request.number || github.event.issue.number || github.ref }}` | ✅ Enforced | ❌ Auto-Merge |
| 26 | `auto-request-review.yml` | `workflow_dispatch` | `${{ github.workflow }}-${{ github.ref }}` | ⚠️ Missing | 🟡 Needs Egress |
| 27 | `auto-reviewer-assign.yml` | `pull_request`, `workflow_dispatch` | `${{ github.workflow }}-${{ github.ref }}` | ✅ Enforced | ✅ Clean |
| 28 | `auto-update-branch.yml` | `push`, `pull_request`, `issue_comment`, `schedule`, `workflow_dispatch` | `auto-update-branch-${{ github.workflow }}-${{ github.event.pull_request.number || github.event.issue.number || github.ref }}` | ✅ Enforced | ✅ Clean |
| 29 | `autodocs.yml` | `workflow_dispatch` | `autodocs-${{ github.ref }}` | ⚠️ Missing | 🟡 Needs Egress |
| 30 | `autofix.yml` | `workflow_dispatch` | `${{ github.workflow }}-${{ github.ref }}` | ⚠️ Missing | 🟡 Needs Egress |
| 31 | `autoheal-ci.yml` | `workflow_dispatch` | `${{ github.workflow }}-${{ github.ref }}` | ✅ Enforced | ✅ Clean |
| 32 | `autolabeler-codeowners.yml` | `pull_request`, `workflow_dispatch` | `${{ github.workflow }}-${{ github.ref }}` | ✅ Enforced | ✅ Clean |
| 33 | `automated-pr-maintenance.yml` | `workflow_dispatch` | `automated-pr-${{ github.ref }}` | ✅ Enforced | ✅ Clean |
| 34 | `automerge-pr.yml` | `workflow_dispatch` | `${{ github.workflow }}-${{ github.ref }}` | ✅ Enforced | ❌ Auto-Merge |
| 35 | `autoupdate-branches.yml` | `push`, `workflow_dispatch` | `${{ github.workflow }}-${{ github.ref }}` | ✅ Enforced | ✅ Clean |
| 36 | `awesome-lint.yml` | `workflow_dispatch` | `${{ github.workflow }}-${{ github.ref }}` | ✅ Enforced | ✅ Clean |
| 37 | `bandit.yml` | `push`, `pull_request`, `schedule` | `bandit-${{ github.ref }}` | ⚠️ Missing | 🟡 Needs Egress |
| 38 | `bot-check-action.yml` | `issues`, `pull_request`, `workflow_dispatch` | `${{ github.workflow }}-${{ github.event.pull_request.number || github.event.issue.number || github.ref }}` | ✅ Enforced | ✅ Clean |
| 39 | `branch-cleanup.yml` | `workflow_dispatch` | `branch-cleanup` | ⚠️ Missing | 🟡 Needs Egress |
| 40 | `branch-sync.yml` | `workflow_dispatch` | `branch-sync-${{ inputs.target_branch }}-${{ github.ref }}` | ⚠️ Missing | 🟡 Needs Egress |
| 41 | `build.yml` | `push`, `pull_request`, `workflow_dispatch` | `${{ github.workflow }}-${{ github.event.pull_request.number || github.ref }}` | ✅ Enforced | ✅ Clean |
| 42 | `cache-cleanup.yml` | `pull_request`, `workflow_dispatch` | `cache-cleanup-${{ github.event.pull_request.number || github.run_id }}` | ⚠️ Missing | 🟡 Needs Egress |
| 43 | `checkbox-trigger.yml` | `workflow_dispatch` | `${{ github.workflow }}-${{ github.ref }}` | ⚠️ Missing | 🟡 Needs Egress |
| 44 | `ci-doctor.yml` | `workflow_dispatch` | `${{ github.workflow }}-${{ github.ref }}` | ✅ Enforced | ✅ Clean |
| 45 | `ci-dokumentor.yml` | `workflow_dispatch` | `${{ github.workflow }}-${{ github.ref }}` | ⚠️ Missing | 🟡 Needs Egress |
| 46 | `ci.yml` | `push`, `pull_request` | `ci-${{ github.ref }}` | ✅ Enforced | ✅ Clean |
| 47 | `clean-engine.yml` | `workflow_dispatch` | `${{ github.workflow }}-${{ github.ref }}` | ✅ Enforced | ✅ Clean |
| 48 | `code-review.yml` | `issue_comment` | `gemini-code-review-${{ github.event.issue.number }}` | ✅ Enforced | ✅ Clean |
| 49 | `code-scanning-cleanup.yml` | `workflow_dispatch` | `code-scanning-cleanup` | ⚠️ Missing | 🟡 Needs Egress |
| 50 | `code-simplifier.lock.yml` | `schedule`, `workflow_dispatch` | `gh-aw-${{ github.workflow }}` | ⚠️ Missing | 🟡 Needs Egress |
| 51 | `codeowners-bot.yml` | `push`, `workflow_dispatch` | `${{ github.workflow }}-${{ github.ref }}` | ✅ Enforced | ✅ Clean |
| 52 | `codeql.yml` | `push`, `pull_request`, `schedule`, `workflow_dispatch` | `codeql-${{ github.ref }}` | ⚠️ Missing | 🟡 Needs Egress |
| 53 | `config-git-actions-bot.yml` | `workflow_dispatch` | `${{ github.workflow }}-${{ github.ref }}` | ✅ Enforced | ✅ Clean |
| 54 | `continuous-benchmark.yml` | `workflow_dispatch`, `push` | `continuous-benchmark-${{ github.ref }}` | ✅ Enforced | ✅ Clean |
| 55 | `continuous-security.yml` | `workflow_dispatch` | `${{ github.workflow }}-${{ github.ref }}` | ⚠️ Missing | 🟡 Needs Egress |
| 56 | `contrast-ai-smartfix.yml` | `workflow_dispatch` | `${{ github.workflow }}-${{ github.ref }}` | ✅ Enforced | ✅ Clean |
| 57 | `copilot-cli.yml` | `workflow_dispatch` | `${{ github.workflow }}-${{ github.ref }}` | ✅ Enforced | ✅ Clean |
| 58 | `copilot-setup-steps.yml` | `workflow_dispatch`, `push` | `${{ github.workflow }}-${{ github.ref }}` | ✅ Enforced | ✅ Clean |
| 59 | `daily-actions-security-audit.yml` | `schedule`, `workflow_dispatch` | `daily-actions-security-audit` | ✅ Enforced | ✅ Clean |
| 60 | `daily-activity-report.lock.yml` | `schedule`, `workflow_dispatch` | `gh-aw-${{ github.workflow }}` | ⚠️ Missing | 🟡 Needs Egress |
| 61 | `daily-doc-sync.lock.yml` | `schedule`, `workflow_dispatch` | `gh-aw-${{ github.workflow }}` | ⚠️ Missing | 🟡 Needs Egress |
| 62 | `daily-pr-review.yml` | `schedule`, `workflow_dispatch` | `daily-pr-review` | ✅ Enforced | ✅ Clean |
| 63 | `daily-workspace-status.yml` | `schedule`, `workflow_dispatch` | `daily-workspace-status` | ⚠️ Missing | 🟡 Needs Egress |
| 64 | `dependabot-auto-merge-cli.yml` | `workflow_dispatch` | `${{ github.workflow }}-${{ github.ref }}` | ✅ Enforced | ❌ Auto-Merge |
| 65 | `dependabot-auto-merge.yml` | `pull_request`, `workflow_dispatch` | `dependabot-auto-merge-${{ github.event.pull_request.number || github.event.inputs.pr_number || github.ref }}` | ✅ Enforced | ❌ Auto-Merge |
| 66 | `dependabot-automerge.yml` | `pull_request_target` | `${{ github.workflow }}-${{ github.event.pull_request.number || github.ref }}` | ✅ Enforced | ❌ Auto-Merge |
| 67 | `dependabot-fetch-metadata.yml` | `pull_request`, `workflow_dispatch` | `${{ github.workflow }}-${{ github.event.pull_request.number || github.ref }}` | ✅ Enforced | ✅ Clean |
| 68 | `dependabot-helper.yml` | `workflow_dispatch` | `${{ github.workflow }}-${{ github.ref }}` | ✅ Enforced | ✅ Clean |
| 69 | `dependabot-issue.yml` | `workflow_dispatch` | `${{ github.workflow }}-${{ github.event.inputs.pr_number || github.ref }}` | ✅ Enforced | ✅ Clean |
| 70 | `dependabot-lockfile-fixer.yml` | `pull_request`, `workflow_dispatch` | `dependabot-lockfile-fixer-${{ github.event.pull_request.number || github.ref }}` | ✅ Enforced | ✅ Clean |
| 71 | `dependabot-risk-report.yml` | `pull_request`, `workflow_dispatch` | `${{ github.workflow }}-${{ github.ref }}` | ✅ Enforced | ✅ Clean |
| 72 | `dependabot-workflow.yml` | `workflow_dispatch` | `${{ github.workflow }}-${{ github.ref }}` | ✅ Enforced | ✅ Clean |
| 73 | `dependafix-ai-remediation.yml` | `workflow_dispatch` | `${{ github.workflow }}-${{ github.event.inputs.pr_number || github.ref }}` | ✅ Enforced | ✅ Clean |
| 74 | `dependencies-autoupdate.yml` | `workflow_dispatch`, `schedule` | `${{ github.workflow }}-${{ github.ref }}` | ✅ Enforced | ✅ Clean |
| 75 | `dependency-audit.yml` | `pull_request`, `schedule`, `workflow_dispatch` | `dependency-audit-${{ github.ref }}` | ⚠️ Missing | 🟡 Needs Egress |
| 76 | `dependency-review.yml` | `pull_request` | `dependency-review-${{ github.event.pull_request.number }}` | ✅ Enforced | ✅ Clean |
| 77 | `dependfix-security-auto-fix.yml` | `schedule`, `workflow_dispatch` | `${{ github.workflow }}-${{ github.ref }}` | ✅ Enforced | ✅ Clean |
| 78 | `docker-sync-repos.yml` | `workflow_dispatch`, `workflow_call` | `${{ github.workflow }}-${{ github.event.pull_request.number || github.ref }}` | ✅ Enforced | ✅ Clean |
| 79 | `enable-automerge-dependabot.yml` | `pull_request`, `workflow_dispatch` | `${{ github.workflow }}-${{ github.ref }}` | ✅ Enforced | ❌ Auto-Merge |
| 80 | `fixed-issues-labeler.yml` | `pull_request`, `workflow_dispatch` | `${{ github.workflow }}-${{ github.ref }}` | ✅ Enforced | ✅ Clean |
| 81 | `gemini-actions.yml` | `workflow_dispatch` | `${{ github.workflow }}-${{ github.ref }}` | ⚠️ Missing | 🟡 Needs Egress |
| 82 | `gemini-code-review-action.yml` | `workflow_dispatch` | `${{ github.workflow }}-${{ github.ref }}` | ✅ Enforced | ✅ Clean |
| 83 | `gemini-review-bot.yml` | `workflow_dispatch` | `${{ github.workflow }}-${{ github.ref }}` | ✅ Enforced | ✅ Clean |
| 84 | `generate-roadmap.yml` | `milestone`, `workflow_dispatch` | `${{ github.workflow }}-${{ github.ref }}` | ✅ Enforced | ✅ Clean |
| 85 | `generator-generic-ossf-slsa3-publish.yml` | `workflow_dispatch`, `release` | `${{ github.workflow }}-${{ github.ref }}` | ⚠️ Missing | 🟡 Needs Egress |
| 86 | `genshdoc.yml` | `workflow_dispatch` | `${{ github.workflow }}-${{ github.ref }}` | ⚠️ Missing | 🟡 Needs Egress |
| 87 | `gh-actions-auto-docs.yml` | `workflow_dispatch` | `gh-actions-auto-docs-${{ github.ref }}` | ⚠️ Missing | 🟡 Needs Egress |
| 88 | `gh-actions-docs.yml` | `workflow_dispatch` | `${{ github.workflow }}-${{ github.ref }}` | ⚠️ Missing | 🟡 Needs Egress |
| 89 | `gh-actions-documenter.yml` | `workflow_dispatch` | `gh-actions-documenter-${{ github.ref }}` | ⚠️ Missing | 🟡 Needs Egress |
| 90 | `git-as-github-actions-bot.yml` | `workflow_dispatch` | `${{ github.workflow }}-${{ github.ref }}` | ✅ Enforced | ✅ Clean |
| 91 | `git-auto-commit.yml` | `workflow_dispatch` | `${{ github.workflow }}-${{ github.ref }}` | ⚠️ Missing | 🟡 Needs Egress |
| 92 | `git-flow-action.yml` | `workflow_dispatch` | `${{ github.workflow }}-${{ github.ref }}` | ⚠️ Missing | 🟡 Needs Egress |
| 93 | `git-pr-release.yml` | `workflow_dispatch` | `git-pr-release-${{ github.ref }}` | ✅ Enforced | ✅ Clean |
| 94 | `gitflow-lifecycle.yml` | `workflow_dispatch` | `${{ github.workflow }}-${{ github.ref }}` | ⚠️ Missing | 🟡 Needs Egress |
| 95 | `github-bot-auto-answer.yml` | `issues`, `workflow_dispatch` | `${{ github.workflow }}-${{ github.event.issue.number || github.ref }}` | ✅ Enforced | ✅ Clean |
| 96 | `github-ci-bot.yml` | `issue_comment`, `pull_request_target`, `workflow_dispatch` | `${{ github.workflow }}-${{ github.event.issue.number || github.event.pull_request.number || github.ref }}` | ✅ Enforced | ✅ Clean |
| 97 | `github-code-review-assistant.yml` | `pull_request`, `workflow_dispatch` | `${{ github.workflow }}-${{ github.event.pull_request.number || github.ref }}` | ✅ Enforced | ✅ Clean |
| 98 | `github-workflow-sync.yml` | `workflow_dispatch` | `${{ github.workflow }}-${{ github.ref }}` | ⚠️ Missing | 🟡 Needs Egress |
| 99 | `google-chat-notification.yml` | `workflow_dispatch`, `workflow_call` | `${{ github.workflow }}-${{ github.ref }}` | ✅ Enforced | ✅ Clean |
| 100 | `hf-hub-sync.yml` | `workflow_dispatch`, `push` | `${{ github.workflow }}-${{ github.event.pull_request.number || github.ref }}` | ✅ Enforced | ✅ Clean |
| 101 | `huggingface-integration.yml` | `workflow_dispatch` | `huggingface-integration-${{ github.ref }}` | ⚠️ Missing | 🟡 Needs Egress |
| 102 | `issue-bot.yml` | `schedule`, `workflow_dispatch` | `${{ github.workflow }}-${{ github.ref }}` | ✅ Enforced | ✅ Clean |
| 103 | `issue-triage.lock.yml` | `issues` | `gh-aw-${{ github.workflow }}-${{ github.event.issue.number || github.run_id }}` | ⚠️ Missing | 🟡 Needs Egress |
| 104 | `labeler.yml` | `pull_request_target`, `workflow_dispatch` | `labeler-${{ github.event.pull_request.number || inputs.pr-number }}` | ✅ Enforced | ✅ Clean |
| 105 | `licensed-audit.yml` | `workflow_dispatch` | `${{ github.workflow }}-${{ github.ref }}` | ⚠️ Missing | 🟡 Needs Egress |
| 106 | `lint-check.yml` | `workflow_dispatch` | `lint-action-${{ github.ref }}` | ⚠️ Missing | 🟡 Needs Egress |
| 107 | `manual.yml` | `workflow_dispatch` | `manual-${{ github.run_id }}` | ⚠️ Missing | 🟡 Needs Egress |
| 108 | `merge-pr-action.yml` | `workflow_dispatch` | `${{ github.workflow }}-${{ github.ref }}` | ✅ Enforced | ❌ Auto-Merge |
| 109 | `merge-pr.yml` | `workflow_dispatch` | `${{ github.workflow }}-${{ github.ref }}` | ✅ Enforced | ❌ Auto-Merge |
| 110 | `microsoft-security-devops.yml` | `push`, `pull_request`, `workflow_dispatch` | `${{ github.workflow }}-${{ github.ref }}` | ✅ Enforced | ✅ Clean |
| 111 | `misspell-review.yml` | `pull_request`, `workflow_dispatch` | `${{ github.workflow }}-${{ github.event.pull_request.number || github.ref }}` | ✅ Enforced | ✅ Clean |
| 112 | `multi-lint-action.yml` | `pull_request`, `workflow_dispatch` | `${{ github.workflow }}-${{ github.ref }}` | ✅ Enforced | ✅ Clean |
| 113 | `no-free-usage.yml` | `issues`, `workflow_dispatch` | `${{ github.workflow }}-${{ github.event.issue.number || github.ref }}` | ✅ Enforced | ✅ Clean |
| 114 | `npm-audit-fix.yml` | `workflow_dispatch`, `schedule` | `${{ github.workflow }}-${{ github.ref }}` | ✅ Enforced | ✅ Clean |
| 115 | `npm-audit.yml` | `pull_request`, `push`, `schedule`, `workflow_dispatch` | `${{ github.workflow }}-${{ github.event.pull_request.number || github.ref }}` | ✅ Enforced | ✅ Clean |
| 116 | `ossar.yml` | `push`, `pull_request`, `schedule` | `ossar-${{ github.ref }}` | ✅ Enforced | ✅ Clean |
| 117 | `patchbot-scanner.yml` | `schedule`, `workflow_dispatch` | `${{ github.workflow }}-${{ github.ref }}` | ✅ Enforced | ✅ Clean |
| 118 | `pipeline-healer.yml` | `workflow_dispatch` | `${{ github.workflow }}-${{ github.ref }}` | ⚠️ Missing | 🟡 Needs Egress |
| 119 | `plan.lock.yml` | `workflow_dispatch` | `gh-aw-${{ github.workflow }}-${{ github.event.issue.number || github.event.pull_request.number || github.run_id }}` | ⚠️ Missing | 🟡 Needs Egress |
| 120 | `playwright-ci-debugger.yml` | `pull_request`, `workflow_dispatch` | `${{ github.workflow }}-${{ github.event.pull_request.number || github.ref }}` | ✅ Enforced | ✅ Clean |
| 121 | `playwright-test-failure-triage-bot.yml` | `workflow_dispatch` | `${{ github.workflow }}-${{ github.ref }}` | ✅ Enforced | ✅ Clean |
| 122 | `pr-automation.yml` | `workflow_dispatch` | `${{ github.workflow }}-${{ github.ref }}` | ✅ Enforced | ✅ Clean |
| 123 | `pr-codename.yml` | `pull_request` | `pr-codename-${{ github.event.pull_request.number }}` | ✅ Enforced | ✅ Clean |
| 124 | `pr-comment-trigger.yml` | `issue_comment` | `pr-comment-${{ github.event.issue.number }}-${{ github.event.comment.id }}` | ✅ Enforced | ✅ Clean |
| 125 | `pr-label-checker.yml` | `workflow_dispatch` | `pr-label-checker-${{ github.event.inputs.pr_number || github.ref }}` | ✅ Enforced | ✅ Clean |
| 126 | `pr-lint.yml` | `pull_request`, `workflow_dispatch` | `pr-lint-${{ github.event.pull_request.number || github.ref }}` | ✅ Enforced | ✅ Clean |
| 127 | `pr-preview.yml` | `pull_request` | `pr-preview-${{ github.event.number }}` | ✅ Enforced | ✅ Clean |
| 128 | `pr-rules-checker.yml` | `workflow_dispatch` | `${{ github.workflow }}-${{ github.ref }}` | ✅ Enforced | ✅ Clean |
| 129 | `pr-triage-bot.yml` | `pull_request`, `workflow_dispatch` | `${{ github.workflow }}-${{ github.ref }}` | ✅ Enforced | ✅ Clean |
| 130 | `pull-request-code-review-bot.yml` | `workflow_dispatch` | `${{ github.workflow }}-${{ github.ref }}` | ✅ Enforced | ✅ Clean |
| 131 | `pylint.yml` | `push`, `pull_request` | `pylint-${{ github.ref }}` | ⚠️ Missing | 🟡 Needs Egress |
| 132 | `python-lint-sarif.yml` | `schedule`, `workflow_dispatch` | `${{ github.workflow }}-${{ github.ref }}` | ✅ Enforced | ✅ Clean |
| 133 | `rational-test-server.yml` | `workflow_dispatch` | `rtas-${{ github.ref }}` | ⚠️ Missing | 🟡 Needs Egress |
| 134 | `reconstruction.yml` | `schedule`, `workflow_dispatch` | `reconstruction-${{ github.ref }}` | ✅ Enforced | ✅ Clean |
| 135 | `release-from-tag.yml` | `push`, `workflow_dispatch` | `release-from-tag-${{ github.ref }}` | ⚠️ Missing | 🟡 Needs Egress |
| 136 | `renovate.yml` | `schedule`, `workflow_dispatch` | `renovate-${{ github.ref }}` | ⚠️ Missing | 🟡 Needs Egress |
| 137 | `repo-file-sync.yml` | `workflow_dispatch` | `${{ github.workflow }}-${{ github.ref }}` | ⚠️ Missing | 🟡 Needs Egress |
| 138 | `repo-maintainer.lock.yml` | `schedule`, `workflow_dispatch` | `gh-aw-${{ github.workflow }}` | ⚠️ Missing | 🟡 Needs Egress |
| 139 | `repository-security-quality.yml` | `pull_request` | `repository-security-quality-${{ github.event.pull_request.number }}` | ⚠️ Missing | 🟡 Needs Egress |
| 140 | `reusable-app-token.yml` | `workflow_call` | `app-token-${{ github.ref }}` | ⚠️ Missing | 🟡 Needs Egress |
| 141 | `reusable-artifact-attestation.yml` | `workflow_call` | `${{ github.workflow }}-${{ github.ref }}-attest` | ✅ Enforced | ✅ Clean |
| 142 | `reusable-comment-pr.yml` | `workflow_dispatch`, `workflow_call` | `${{ github.workflow }}-${{ inputs.pr_number || github.event.pull_request.number || github.event.issue.number || github.ref }}` | ✅ Enforced | ✅ Clean |
| 143 | `reusable-deployment.yml` | `workflow_call` | `deployment-${{ inputs.environment }}-${{ github.ref }}` | ✅ Enforced | ✅ Clean |
| 144 | `reusable-dispatch-method.yml` | `workflow_dispatch`, `workflow_call` | `${{ github.workflow }}-${{ github.ref }}-${{ inputs.target_repo }}` | ⚠️ Missing | 🟡 Needs Egress |
| 145 | `reusable-manual-approval-gate.yml` | `workflow_call` | `manual-approval-${{ github.workflow }}-${{ github.run_id }}` | ✅ Enforced | ✅ Clean |
| 146 | `reusable-pr-deploy.yml` | `workflow_call` | `pr-deploy-${{ github.ref }}` | ✅ Enforced | ✅ Clean |
| 147 | `reusable-stepsecurity-token.yml` | `workflow_call` | `stepsecurity-token-${{ github.workflow }}-${{ github.run_id }}` | ✅ Enforced | ✅ Clean |
| 148 | `reusable-trigger-workflow-wait.yml` | `workflow_dispatch`, `workflow_call` | `${{ github.workflow }}-${{ github.ref }}` | ⚠️ Missing | 🟡 Needs Egress |
| 149 | `reusable-update-pr-branches.yml` | `workflow_call` | `reusable-update-pr-branches-${{ inputs.base_branches }}` | ✅ Enforced | ✅ Clean |
| 150 | `reusable-workflow-dispatch-wait.yml` | `workflow_dispatch`, `workflow_call` | `${{ github.workflow }}-${{ github.ref }}` | ⚠️ Missing | 🟡 Needs Egress |
| 151 | `reusable-workflow-dispatch.yml` | `workflow_dispatch`, `workflow_call` | `${{ github.workflow }}-${{ github.ref }}` | ⚠️ Missing | 🟡 Needs Egress |
| 152 | `reviewdog-suggester.yml` | `pull_request`, `workflow_dispatch` | `${{ github.workflow }}-${{ github.event.pull_request.number || github.ref }}` | ✅ Enforced | ✅ Clean |
| 153 | `run-evals.yml` | `workflow_dispatch`, `schedule` | `run-evals` | ⚠️ Missing | 🟡 Needs Egress |
| 154 | `runner-disk-cleaner.yml` | `workflow_dispatch`, `workflow_call` | `${{ github.workflow }}-${{ github.ref }}` | ⚠️ Missing | 🟡 Needs Egress |
| 155 | `safe-dependabot.yml` | `pull_request`, `workflow_dispatch` | `${{ github.workflow }}-${{ github.ref }}` | ✅ Enforced | ✅ Clean |
| 156 | `sak-family-agent-contract.yml` | `push`, `pull_request`, `workflow_dispatch` | `sak-family-agent-contract-${{ github.ref }}` | ⚠️ Missing | 🟡 Needs Egress |
| 157 | `scorecard.yml` | `branch_protection_rule`, `schedule`, `push`, `workflow_dispatch` | `scorecard` | ⚠️ Missing | 🟡 Needs Egress |
| 158 | `secret-scan.yml` | `push`, `pull_request`, `schedule`, `workflow_dispatch` | `secret-scan-${{ github.ref }}` | ✅ Enforced | ✅ Clean |
| 159 | `self-approve.yml` | `workflow_dispatch` | `${{ github.workflow }}-${{ github.ref }}` | ✅ Enforced | ❌ Auto-Merge |
| 160 | `semantic-tagging.yml` | `push`, `workflow_dispatch` | `semantic-tagging` | ✅ Enforced | ✅ Clean |
| 161 | `set-bot-github-user.yml` | `workflow_dispatch`, `workflow_call` | `${{ github.workflow }}-${{ github.ref }}` | ✅ Enforced | ✅ Clean |
| 162 | `setup-agent-skills.yml` | `workflow_dispatch` | `${{ github.workflow }}-${{ github.ref }}` | ✅ Enforced | ✅ Clean |
| 163 | `setup-github-actions-bot.yml` | `workflow_dispatch`, `workflow_call` | `${{ github.workflow }}-${{ github.ref }}` | ✅ Enforced | ✅ Clean |
| 164 | `setup-github-app-as-bot.yml` | `workflow_dispatch` | `${{ github.workflow }}-${{ github.ref }}` | ✅ Enforced | ✅ Clean |
| 165 | `skill-pr-reviewer.lock.yml` | `pull_request`, `workflow_dispatch` | `gh-aw-${{ github.workflow }}-${{ github.event.issue.number || github.event.pull_request.number || github.run_id }}-${{ github.event_name == 'pull_request' && 'pull_request' || 'command' }}` | ⚠️ Missing | 🟡 Needs Egress |
| 166 | `sonarcloud.yml` | `push`, `pull_request`, `workflow_dispatch` | `sonarcloud-${{ github.ref }}` | ✅ Enforced | ✅ Clean |
| 167 | `stale.yml` | `schedule` | `stale` | ⚠️ Missing | 🟡 Needs Egress |
| 168 | `step-ci.yml` | `workflow_dispatch` | `${{ github.workflow }}-${{ github.ref }}` | ⚠️ Missing | 🟡 Needs Egress |
| 169 | `subprojects.yml` | `push`, `pull_request` | `subprojects-${{ github.ref }}` | ⚠️ Missing | 🟡 Needs Egress |
| 170 | `summary.yml` | `issues` | `summarize-issue-${{ github.event.issue.number }}` | ⚠️ Missing | 🟡 Needs Egress |
| 171 | `sync-branch-action.yml` | `workflow_dispatch` | `${{ github.workflow }}-${{ github.ref }}` | ⚠️ Missing | 🟡 Needs Egress |
| 172 | `the-auditor.yml` | `workflow_dispatch` | `${{ github.workflow }}-${{ github.ref }}` | ⚠️ Missing | 🟡 Needs Egress |
| 173 | `update-pr-branches-from-main.yml` | `push`, `schedule`, `workflow_dispatch` | `update-pr-branches-${{ github.ref_name }}` | ✅ Enforced | ✅ Clean |
| 174 | `update-pr-reminder.yml` | `workflow_dispatch` | `${{ github.workflow }}-${{ github.ref }}` | ✅ Enforced | ✅ Clean |
| 175 | `verified-bot-commit.yml` | `workflow_dispatch`, `workflow_call` | `${{ github.workflow }}-${{ github.ref }}` | ✅ Enforced | ✅ Clean |
| 176 | `verify-assets.yml` | `workflow_dispatch`, `schedule` | `${{ github.workflow }}` | ⚠️ Missing | 🟡 Needs Egress |
| 177 | `wait-for-workflow.yml` | `workflow_dispatch` | `${{ github.workflow }}-${{ github.ref }}` | ⚠️ Missing | 🟡 Needs Egress |
| 178 | `weekly-agents-md-sync.lock.yml` | `schedule`, `workflow_dispatch` | `gh-aw-${{ github.workflow }}` | ⚠️ Missing | 🟡 Needs Egress |
| 179 | `weekly-maintenance.yml` | `schedule`, `workflow_dispatch` | `weekly-maintenance` | ✅ Enforced | ✅ Clean |
| 180 | `weekly-workflow-sync-validation.yml` | `schedule`, `workflow_dispatch` | `weekly-workflow-sync-validation` | ⚠️ Missing | 🟡 Needs Egress |
| 181 | `weekly-workflow-validation.yml` | `schedule`, `workflow_dispatch` | `weekly-workflow-validation` | ⚠️ Missing | 🟡 Needs Egress |
| 182 | `wiki-page-maintenance.yml` | `workflow_dispatch` | `wiki-maintenance-${{ github.ref }}` | ⚠️ Missing | 🟡 Needs Egress |
| 183 | `wiki-reverse-sync.yml` | `gollum`, `workflow_dispatch` | `wiki-reverse-sync` | ✅ Enforced | ✅ Clean |
| 184 | `wiki-sync.yml` | `push`, `workflow_dispatch` | `wiki-sync-${{ github.ref }}` | ✅ Enforced | ✅ Clean |
| 185 | `workflow-conclusion.yml` | `workflow_dispatch` | `${{ github.workflow }}-${{ github.ref }}` | ⚠️ Missing | 🟡 Needs Egress |
| 186 | `workflow-doctor.yml` | `workflow_dispatch` | `${{ github.workflow }}-${{ github.ref }}` | ✅ Enforced | ✅ Clean |
| 187 | `workflow-immortality.yml` | `workflow_dispatch` | `${{ github.workflow }}-${{ github.ref }}` | ⚠️ Missing | 🟡 Needs Egress |
| 188 | `workflow-queue.yml` | `workflow_dispatch`, `workflow_call` | `${{ github.workflow }}-${{ github.ref }}` | ⚠️ Missing | 🟡 Needs Egress |
| 189 | `workflow-run-wait.yml` | `workflow_dispatch` | `${{ github.workflow }}-${{ github.ref }}` | ⚠️ Missing | 🟡 Needs Egress |
| 190 | `workflow-status-indicator.yml` | `workflow_dispatch` | `${{ github.workflow }}-${{ github.ref }}` | ⚠️ Missing | 🟡 Needs Egress |

---

## 5. Optimization Roadmap & Verification Invariants

1. **CLI Invariant:** `sak ci audit` runs locally and reproduces all audit findings in < 5 seconds.
2. **Security Invariant:** 0 auto-merge actions allowed across the entire repository.
3. **Coverage Floor:** Core test suite maintains $\ge 96.0\%$ minimum coverage.
4. **Supply Chain Floor:** 100% of workflows enforce StepSecurity Harden-Runner.
5. **Persona Parity:** 100% byte-for-byte parity across all 6 Sak Family personas.
