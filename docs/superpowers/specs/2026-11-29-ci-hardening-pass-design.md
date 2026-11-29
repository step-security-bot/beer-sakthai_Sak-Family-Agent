# CI hardening pass — design

**Status:** draft, pending builder-check + owner approval.
**Author:** Claude (session `019z3yRqozh2u2PMDGgTyLnU`) with beer-sakthai.
**Date:** 2026-11-29.
**Related:** brainstorm transcript (same session), security audit (same session),
docs/security-hardening.md.

## Intent and the why

A **general CI/security hardening pass** on `.github/workflows/` and its config
companions. No specific incident drives this; this is continuous improvement.
Two audits in this session identified the gaps: one proposed a 4-workflow
rewrite (approach C, dropped), the other mapped the existing 178-workflow
surface and ranked findings from critical-operational to low (approach A
alone, insufficient). This design is **approach B** — patch the audit findings
AND add the five new capabilities from the first-turn spec, without rewriting
any existing workflow.

## Goals

- Add `step-security/harden-runner` (pinned v2.23.0) as the **first step** of
  every security-sensitive job that currently lacks it (**22 jobs across
  13 workflows** — list below; count resolved during builder-check by
  inspecting the five previously-unknown workflows).
- Add explicit `timeout-minutes:` to every job that currently has none
  (20 jobs across 11 workflows).
- Narrow `.gitleaks.toml`'s README allowlist pattern from `README\.md$`
  (plain-substring match on any path) to `(^|/)README\.md$` (anchored to a
  path segment).
- Refresh `SECURITY-INSIGHTS.yml`: remove the stale Bandit "no SARIF
  currently" claim (Bandit SARIF *is* uploaded today), bump
  `header.last-updated` and `header.last-reviewed`.
- Add five new capabilities (PR2):
  1. **PR annotation when `.gitleaksignore` is modified** — warns reviewers
     that a fingerprint-silencing change needs manual verification.
  2. **Case-insensitive path collision guard** — fails CI if two tracked
     paths differ only by case (prevents `.Jules/` vs `.jules/` regressions
     on case-insensitive filesystems).
  3. **Weekly mutation testing** — new `workflow_dispatch` + `schedule`
     workflow running `make mutation`.
  4. **`secure-registry: true`** on the dashboard `apps.yml::dashboard` npm
     job — free StepSecurity cooldown + compromised-package blocking for
     public repos.
  5. **Markdownlint + textlint** configs + a docs-quality job, starting
     non-blocking (`continue-on-error: true`), with a tightening plan.
- Preserve the **required status check `Quality gates`**. This is the
  display `name:` on the `quality` job (job key) in
  `repository-security-quality.yml`. Verified at edit time:
  ```yaml
    quality:
      name: Quality gates
  ```
  Do not change either the key `quality` or the display `name: Quality
  gates`. New sibling jobs (`docs-quality`, `path-collision-guard`) must
  NOT shadow that display name.
- Preserve every code-scanning SARIF producer (CodeQL, Bandit, Scorecard,
  OSSAR, SonarCloud, gitleaks). A SARIF alert only closes when a *newer*
  analysis from the same tool stops reporting it — deleting a producer
  freezes its alerts open forever.

## Non-goals

- **No consolidation or rewrite** of existing workflows. Approach C was
  dropped: the existing 178 workflows are already SHA-pinned, Node 24,
  injection-free, and carry documented rationale in comments. Rewriting
  them trades proven working gates for cosmetic consolidation.
- **No changes to the paid-LLM AI workflows** (`autoheal` in `ci.yml`,
  `ai-code-guard.yml`, `ai-pr-reviewer.yml`, `gemini-*.yml`, `code-review.yml`,
  `the-auditor.yml`, `continuous-security.yml`, `dependafix-ai-remediation.yml`,
  and the compiled `*.lock.yml` agentics). All are gated on secret presence;
  policy decision is deferred to a separate change.
- **No credential revocation**. The `.gitleaksignore` baselines fingerprints
  for three real credentials (Kaggle, Composio, Mistral) that must be
  revoked at the providers by Beer directly. This is an operational task,
  not a CI change.
- **No changes to the required status check list in Branch Protection
  settings**. That is a repository *setting* only an owner can change in
  GitHub UI; a commit cannot modify it.

## Anti-goals (failure, even if it technically works)

- A change that strands the `Quality gates` required status check. GitHub
  returns `HTTP 405` and refuses the merge if that check is required but
  absent. **Verify the job name `Quality gates` survives every edit to
  `repository-security-quality.yml`.**
- A change that deletes any SARIF-producing job to silence its alerts.
- A change that adds a paid-LLM API call to PR/push CI (zero-budget rule).
- A new workflow whose install step is not hash-pinned (Scorecard
  Pinned-Dependencies finding; new installers must follow the
  `.github/*-requirements.in` → `.github/*-requirements.lock` pattern).
- A top-level `permissions:` that grants more than `contents: read` with
  per-job narrowing. Fail-closed.

## Constraints

- **Third-party action pinning**: 40-char commit SHA + `# vX.Y.Z` comment.
  Dependabot already bumps these across the repo.
- **Action versions already in use** (reuse these; do not introduce new
  versions without reason):
  - `step-security/harden-runner@aebdcf6156ab6691adf63218240e476564a1ed4c # v2.23.0`
  - `actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1`
  - `actions/setup-python@6d4fd22b20465ccc0f7354476588e8df7c9ca0e0 # v7.1.0`
  - `actions/setup-node@949feb2413d6458794dcd2491c4babbbce0c15c1 # v7.1.0`
  - `astral-sh/setup-uv@1db35dd8eee11c5894872e0b383ae6c406cf738d # v10.4.0`
- **Hash-locked pip installs**: new Python tooling installs via
  `python -m pip install --require-hashes -r .github/<tool>-requirements.lock`.
  Lock files regenerated with `scripts/gen_hash_lock.py` (see its header
  for the invocation).
- **`persist-credentials: false`** on every `actions/checkout` except the
  documented exception in `git-auto-commit.yml` (which needs `: true` to
  commit back — already set explicitly).
- **harden-runner egress policy**: `audit` on the 12 jobs this design adds
  it to. Not `block`, because several rely on package registries the
  current audit-mode runs don't yet enumerate. A follow-up change can
  tighten to `block` after an audit-mode run captures the required
  destinations.
- **No new production dependencies**. markdownlint and textlint are
  dev/CI-only; they do not enter `pyproject.toml` or `package.json`
  production deps.

## Approaches considered

**Approach A — Patch audit findings only, one PR.** Smallest. Closes the
audit medium/low findings only. Leaves the five first-turn-spec capability
gaps open. Rejected because Beer asked for a general hardening pass and
those gaps are real.

**Approach B — Patch + close first-turn-spec gaps, two PRs. (CHOSEN.)**
Everything in A, plus the five new capabilities. Keeps blast radius
contained to additive changes. Git history stays legible — PR1 lands fast;
PR2 can iterate on markdownlint ruleset without blocking PR1.

**Approach C — Rewrite 12 workflows into 4 new ones.** Largest. First-turn
spec's original ask. Rejected after the audit showed existing workflows are
already high-quality; the rewrite is mostly cosmetic and risks stranding
the required `Quality gates` check.

## The how — PR1 (patch)

### Edit list

Every change is additive or a one-token substitution; no logic changes.

#### 1. Add `Harden Runner` first step to 12 jobs

Insert, as the first step inside each `steps:` list:

```yaml
      - name: Harden Runner
        uses: step-security/harden-runner@aebdcf6156ab6691adf63218240e476564a1ed4c # v2.23.0
        with:
          egress-policy: audit
```

Files/jobs:

| File | Jobs to patch |
|---|---|
| `codeql.yml` | `analyze` (matrix leg x3, single `steps:` list) |
| `bandit.yml` | `bandit` |
| `scorecard.yml` | `analysis` |
| `pylint.yml` | `build` (matrix leg x2, single `steps:` list) |
| `repository-security-quality.yml` | `skill-validation`, `quality`, `security` (3 jobs) |
| `dependency-audit.yml` | `pip-audit` |
| `continuous-security.yml` | `devsecops-scan` |
| `run-evals.yml` | 4 jobs — all (resolved: `grep -cE "^    runs-on:"`) |
| `subprojects.yml` | 2 jobs — all |
| `sak-family-agent-contract.yml` | 1 job |
| `agent-self-evolution.yml` | 1 job |
| `lint-check.yml` | 1 job |
| `secret-scan.yml` | `gitleaks` (the existing `branch-sweep` job already has it; add to the main `gitleaks` job too) |

Total: 11 named jobs + 9 inferred jobs in the five previously-unknown
workflows + 1 missing job in `secret-scan.yml` + the 3 `repository-security-quality.yml`
jobs = **22 jobs across 13 workflows**.

#### 2. Add `timeout-minutes:` to 20 jobs across 11 workflows

Pick sensible values. Rule of thumb: 15 for bots, 20 for lint/validation,
30 for test suites, 45 for CodeQL-scale jobs. Place at the same indent as
`runs-on:`.

| File | Jobs | Timeout each |
|---|---|---|
| `agentics-maintenance.yml` | 10 of 12 jobs | 15 each (bots) |
| `auto-issue-bot.yml` | 1 | 10 |
| `codeowners-bot.yml` | 1 | 10 |
| `generator-generic-ossf-slsa3-publish.yml` | 1 | 30 |
| `github-bot-auto-answer.yml` | 1 | 10 |
| `github-ci-bot.yml` | 1 | 15 |
| `google-chat-notification.yml` | 1 | 10 |
| `issue-bot.yml` | 1 | 10 |
| `set-bot-github-user.yml` | 1 | 10 |
| `setup-github-actions-bot.yml` | 1 | 10 |
| `verified-bot-commit.yml` | 1 | 15 |

Builder: inspect each `agentics-maintenance.yml` job individually — some
are longer-running than others; size per job rather than apply 15 to all.

#### 3. `.gitleaks.toml` README pattern narrow

In `.gitleaks.toml`, the `[allowlist].paths` entry:

```diff
-  '''README\.md$''',
+  '''^README\.md$''',
```

Add an adjacent comment:

```toml
  # Anchored to the repository root. The original pattern silenced any
  # path ending in README.md (e.g. ``secrets/leaked-README.md``).
  # Intermediate ``(^|/)README\.md$`` would still have allowlisted every
  # nested README (e.g. ``vendor/README.md``), which is not the intent
  # either -- a nested README.md with a real secret should fail the scan.
```

Codex review flagged the intermediate pattern during design review
(P2, 2026-11-29). `^` anchoring to the repo root is the correct fix.

#### 4. `SECURITY-INSIGHTS.yml` refresh

Two edits, same file:

- Update the `header`:
  ```diff
  -  last-updated: "2026-11-20"
  -  last-reviewed: "2026-11-20"
  +  last-updated: "2026-12-XX"     # PR merge date
  +  last-reviewed: "2026-12-XX"
  ```
- Fix the Bandit tool entry's `comment`:
  ```diff
  -        Runs as a gate in ci.yml with `-c pyproject.toml` over the installed
  -        package. Note this publishes no SARIF: the workflow that uploaded
  -        Bandit results to code scanning is not currently on main.
  +        Runs in two places: ci.yml as a gating linter scoped to the
  +        installed package, and .github/workflows/bandit.yml as a weekly +
  +        per-change SARIF producer uploading to Code Scanning via
  +        github/codeql-action/upload-sarif.
  ```

#### 5. (PR1 complete — no other edits)

### PR1 verification

- `git diff --stat` shows only the files listed above.
- `zizmor --no-online-audits --config .github/zizmor.yml .github/workflows/`
  clean.
- `python scripts/lint_workflow_permissions.py` clean.
- `gh pr create --draft`. CI's `Quality gates` passes. CodeQL, Bandit,
  Scorecard SARIF uploads continue to produce.

## The how — PR2 (new capabilities)

### 6. `.gitleaksignore` modification → PR warning annotation

New job in `secret-scan.yml`:

```yaml
  warn-on-gitleaksignore-change:
    name: Warn when .gitleaksignore is modified
    if: github.event_name == 'pull_request'
    runs-on: ubuntu-latest
    timeout-minutes: 5
    permissions:
      contents: read
    steps:
      - name: Harden Runner
        uses: step-security/harden-runner@aebdcf6156ab6691adf63218240e476564a1ed4c # v2.23.0
        with:
          egress-policy: audit
      - name: Checkout repository
        uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
        with:
          persist-credentials: false
          fetch-depth: 0
      - name: Detect .gitleaksignore change
        env:
          BASE_SHA: ${{ github.event.pull_request.base.sha }}
          HEAD_SHA: ${{ github.event.pull_request.head.sha }}
        run: |
          if git diff --name-only "$BASE_SHA" "$HEAD_SHA" | grep -qx '.gitleaksignore'; then
            echo "::warning file=.gitleaksignore::This PR modifies .gitleaksignore. Each new fingerprint silences a specific commit:file:rule:line in gitleaks; a reviewer must verify the fingerprint is not suppressing a live secret. See .gitleaksignore header for the operational-action-required note."
          fi
```

Non-blocking by design — this is a reviewer prompt, not a gate.

### 7. Case-insensitive path collision guard

> **⚠ Blocker surfaced during builder-check.** The repository currently
> has one case-only collision:
> ```
> .Jules/palette.md
> .jules/palette.md
> ```
> Adding this guard as-written fails PR2 at merge. See "Open user decisions"
> at the end of this doc — one of two user-facing calls is **which of the
> two files to keep**, so PR2 can land green. The alternative is to start
> the guard with `continue-on-error: true` (like markdownlint) and clean
> up in a follow-up. The design below assumes the user picks "keep one;
> delete the other" and names the keeper; the implementation is otherwise
> identical.

New job in `repository-security-quality.yml` (alongside `security`):

```yaml
  path-collision-guard:
    name: Case-insensitive path collision
    runs-on: ubuntu-latest
    timeout-minutes: 5
    permissions:
      contents: read
    steps:
      - name: Harden Runner
        uses: step-security/harden-runner@aebdcf6156ab6691adf63218240e476564a1ed4c # v2.23.0
        with:
          egress-policy: audit
      - name: Checkout repository
        uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
        with:
          persist-credentials: false
      - name: Check for case-only path collisions
        # ``git ls-files -z`` emits NUL-delimited paths so entries with spaces
        # (or any other shell-significant character) survive the scan intact.
        # An earlier awk pipeline split on whitespace and would have missed a
        # collision when the path contained spaces (Codex P2, 2026-11-29).
        run: |
          set -euo pipefail
          dupes=$(git ls-files -z | python3 - <<'PY'
          import sys
          seen = {}
          dupes = set()
          for path in sys.stdin.buffer.read().split(b"\0"):
              if not path:
                  continue
              p = path.decode("utf-8")
              lower = p.lower()
              prior = seen.get(lower)
              if prior is None:
                  seen[lower] = p
              elif prior != p:
                  dupes.add(prior)
                  dupes.add(p)
          for p in sorted(dupes):
              print(p)
          PY
          )
          if [ -n "$dupes" ]; then
            echo "::error::Case-insensitive path collision(s) detected (would clash on case-insensitive filesystems):"
            printf '%s\n' "$dupes"
            exit 1
          fi
          echo "No case-only path collisions."
```

### 8. Weekly mutation testing

New file `.github/workflows/mutation.yml`:

```yaml
name: Mutation testing

on:
  workflow_dispatch:
  schedule:
    # Saturdays 07:30 UTC — off-peak window, enough buffer before the
    # weekly dependency-audit and run-evals jobs on Monday.
    - cron: '30 7 * * 6'

permissions:
  contents: read

# No `concurrency` block on purpose. Codex (P2, 2026-11-29) pointed out that
# ``cancel-in-progress: false`` still lets GitHub's single-pending-queue
# cancel a pending run when a newer one arrives, dropping a dispatch's
# results. workflow_dispatch + a weekly cron are unlikely to collide; if two
# runs ever queue, let both complete and compare the artifacts.

jobs:
  mutation:
    name: Run mutmut on core seam modules
    runs-on: ubuntu-latest
    # mutmut's full run can take over an hour; cap conservatively.
    timeout-minutes: 180
    permissions:
      contents: read
    steps:
      - name: Harden Runner
        uses: step-security/harden-runner@aebdcf6156ab6691adf63218240e476564a1ed4c # v2.23.0
        with:
          egress-policy: audit
      - name: Checkout repository
        uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
        with:
          persist-credentials: false
      - name: Set up Python
        uses: actions/setup-python@6d4fd22b20465ccc0f7354476588e8df7c9ca0e0 # v7.1.0
        with:
          python-version: "3.12"
      - name: Install uv
        uses: astral-sh/setup-uv@1db35dd8eee11c5894872e0b383ae6c406cf738d # v10.4.0
        with:
          enable-cache: true
          cache-dependency-glob: "uv.lock"
      - name: Install dependencies
        # `--all-extras` already includes `mutation`; passing `--extra mutation`
        # separately is redundant and uv rejects the combination in some
        # versions. The mutmut extra lands via `--all-extras`.
        run: uv sync --locked --all-extras --dev
      - name: Run mutation testing
        # make mutation already appends `|| true` to the mutmut run; survivors
        # are a signal, not a build-failure. The report upload is the artifact.
        #
        # ``shell: bash`` + ``set -o pipefail`` ensure that a nonzero exit from
        # ``make`` propagates past ``tee``; the default GitHub Actions shell
        # runs without pipefail and would report tee's success instead
        # (Codex P2, 2026-11-29).
        shell: bash
        run: |
          set -euo pipefail
          make mutation | tee mutmut-report.txt
      - name: Upload mutmut results
        if: always()
        uses: actions/upload-artifact@cf430e030ddbb5b0abf93d22962f4752f3646cd9 # v7.0.2
        with:
          name: mutmut-results
          path: mutmut-report.txt
          if-no-files-found: error
          retention-days: 30
```

### 9. `secure-registry: true` on dashboard npm job

In `apps.yml::dashboard`, modify the `Harden Runner` step:

```diff
       - name: Harden Runner
         uses: step-security/harden-runner@aebdcf6156ab6691adf63218240e476564a1ed4c # v2.23.0
         with:
           egress-policy: audit
+          secure-registry: true
```

Reason: free StepSecurity Secure Registry protection on public repos —
48h cooldown on new npm releases and blocks known-compromised packages.
No cost, no secret, no code change elsewhere.

### 10. Markdownlint + textlint

**Delivery decision (settled during builder-check):** install via a tiny
`.github/docs-lint/` project using `npm ci` against a `package-lock.json`,
not `npm install -g`. This matches the existing hash-locked pattern used
by `apps.yml::dashboard` (`npm ci` → integrity-hash-verified against
lockfile), satisfies Scorecard Pinned-Dependencies, and is auditable by
zizmor. Marketplace actions are an alternative, but none cover textlint
cleanly — the project-dir approach covers both tools uniformly.

Files to create:

**`.github/docs-lint/package.json`:**

```json
{
  "name": "@local/docs-lint",
  "version": "0.0.0",
  "private": true,
  "description": "CI-only docs linters. Not published; not part of the dashboard.",
  "devDependencies": {
    "markdownlint-cli2": "0.17.2",
    "textlint": "14.0.4",
    "textlint-rule-terminology": "5.0.12"
  }
}
```

**`.github/docs-lint/package-lock.json`:** generated by running
`npm install` in that directory and committing the result. This is the
load-bearing file: `npm ci` verifies every integrity hash in it.

**`.markdownlint.json`** (at repo root):

```json
{
  "default": true,
  "line-length": false,
  "no-inline-html": false,
  "first-line-h1": true,
  "no-bare-urls": false,
  "no-duplicate-heading": { "siblings_only": true },
  "fenced-code-language": false,
  "ul-style": false
}
```

Rationale per rule:
- `line-length`: off — documentation in this repo deliberately wraps long.
- `no-inline-html`: off — the docs legitimately use HTML for tables and
  details blocks.
- `first-line-h1`: on — enforces that docs start with `# Title`.
- `no-bare-urls`: off — many docs cite URLs inline.
- `no-duplicate-heading siblings_only`: duplicate headings allowed across
  sections, not within the same section.
- `fenced-code-language`: off initially — plenty of code blocks lack
  language tags; tighten later.
- `ul-style`: off — repo mixes `*` and `-` bullets.

**`.textlintrc`:**

```json
{
  "rules": {
    "terminology": {
      "defaultTerms": true
    }
  }
}
```

Starts minimal. `terminology` catches common capitalization mistakes
(GitHub, JavaScript, etc.). Add rules later once baseline noise is zero.

**New job in `repository-security-quality.yml`:**

```yaml
  docs-quality:
    name: Docs quality (markdownlint + textlint)
    runs-on: ubuntu-latest
    timeout-minutes: 10
    # Start non-blocking. Tightening to blocking happens in a follow-up PR
    # once the first-run findings are addressed. The job still publishes
    # annotations and the Actions summary, so the signal is visible even
    # while failures don't block.
    continue-on-error: true
    permissions:
      contents: read
    steps:
      - name: Harden Runner
        uses: step-security/harden-runner@aebdcf6156ab6691adf63218240e476564a1ed4c # v2.23.0
        with:
          egress-policy: audit
      - name: Checkout repository
        uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
        with:
          persist-credentials: false
      - name: Set up Node.js
        uses: actions/setup-node@949feb2413d6458794dcd2491c4babbbce0c15c1 # v7.1.0
        with:
          node-version: "22"
          cache: npm
          cache-dependency-path: .github/docs-lint/package-lock.json
      - name: Install docs linters (hash-verified)
        working-directory: .github/docs-lint
        run: npm ci --no-fund --no-audit
      - name: Run markdownlint
        # Call via the binary in the project node_modules — avoids any
        # global/npx download path. Ignore patterns honor .markdownlintignore.
        run: |
          .github/docs-lint/node_modules/.bin/markdownlint-cli2 \
            "**/*.md" "#node_modules" "#build" "#.venv" "#.github/docs-lint"
      - name: Run textlint
        # Run from inside .github/docs-lint/ so textlint resolves rule
        # packages (e.g. textlint-rule-terminology) from the local
        # node_modules via Node's standard module-resolution. The earlier
        # spec used ``--rulesdir``, which loads custom rule FILES, not
        # installed rule PACKAGES — the ``terminology`` rule would then
        # fail to resolve and the step would error before linting a
        # single file (Codex P2, 2026-11-29). Passing ``-c`` with a path
        # relative to the working directory keeps the config at the repo
        # root while globs expand from the working directory.
        working-directory: .github/docs-lint
        run: |
          ./node_modules/.bin/textlint \
            -c ../../.textlintrc \
            '../../docs/**/*.md' '../../README.md'
```

**Tightening plan**: once first-run findings are resolved in a follow-up
PR, flip `continue-on-error: true` → `false` in the same place.

**Honor the ignore files**: `markdownlint-cli2` reads
`.markdownlintignore` automatically; `textlint` reads `.textlintignore`
automatically. Both already exist with the single entry
`docs/superpowers/plans/**`.

### PR2 verification

- `.gitleaksignore` modified in a test PR → warning annotation appears.
- A test path collision (e.g. `Docs/README.md` + `docs/readme.md` tracked
  simultaneously) → `path-collision-guard` fails.
- `mutation.yml` dry-run via `workflow_dispatch` produces an artifact.
- Dashboard CI continues to pass with `secure-registry: true`.
- `docs-quality` runs, prints findings, does NOT fail PRs.

## What's left to the builder

- Timeout values for `agentics-maintenance.yml`'s 10 jobs — inspect per-job
  length and size accordingly.
- The specific job list in `run-evals.yml`, `subprojects.yml`,
  `sak-family-agent-contract.yml`, `agent-self-evolution.yml`,
  `lint-check.yml` — read each, add harden-runner as first step per job.
- Final pinned versions of `markdownlint-cli2` and `textlint` at PR time
  (choose latest stable; add a comment with the choice date).
- Whether `agentic_commands.yml`, `anchore-sbom.yml`, and the other 50+
  already-harden-runner workflows need `secure-registry: true` added too
  (strict reading of the first-turn spec says yes for every Node/npm job;
  only `apps.yml::dashboard` currently runs `npm ci`, so start there and
  extend if any other npm job appears).

## My calls (please check these during approval)

- **Markdownlint starts non-blocking.** `continue-on-error: true` on
  day one; follow-up PR flips to blocking after a docs-cleanup round.
  Override: set it to `false` at PR2 time if you want enforcement now.
- **harden-runner `egress-policy: audit`**, not `block`. Block mode
  needs an allowlist of required destinations per job, which a
  follow-up change can capture after audit-mode runs expose them.
- **No consolidation** — the existing 12 workflows the first-turn spec
  wanted to retire are kept as-is. Audit showed they're high-quality.
- **AI/paid-LLM workflows untouched.** Separate policy decision; not
  this PR.
- **Credential revocation is Beer's task**, not part of this change.
  Tracked in `docs/security-hardening.md` and `.gitleaksignore` header.
- **Dependency-review, zizmor, actionlint, SonarCloud, OSSAR, pip-audit,
  npm-audit, SBOM** — all untouched. They work.
- **Mutation schedule: Saturday 07:30 UTC**. Off-peak; sufficient buffer
  before Monday's dependency-audit and run-evals.

## Open user decisions (bring back to owner before PR2)

Surfaced during builder-check. Design doc otherwise ready.

**Q1 — `.Jules/palette.md` vs `.jules/palette.md`: which file stays?**
The guard in PR2 fails CI on first run with the current collision. Three
options:
- **A** — keep `.jules/palette.md`, delete `.Jules/`. Matches the
  lowercase convention used by other dotfile dirs in the repo.
- **B** — keep `.Jules/palette.md`, delete `.jules/`.
- **C** — don't clean up; start the guard with `continue-on-error: true`
  like markdownlint. Keeps both files, defers the decision.

My pick: **A**. The keeper matches `.github/`, `.githooks/`, `.textlintignore`
style. Needs your call either way.

**Q2 — Paid-LLM AI workflows: does the "no changes" non-goal exclude
adding Harden Runner to them?**
The non-goals explicitly exclude "changes" to the paid-LLM workflows
(`autoheal` in `ci.yml`, `ai-code-guard.yml`, `ai-pr-reviewer.yml`,
`gemini-*.yml`, `code-review.yml`, `the-auditor.yml`,
`continuous-security.yml`, `dependafix-ai-remediation.yml`, plus the
compiled `*.lock.yml` agentics). Harden Runner is purely additive and
has no LLM impact. The intent of the non-goal was to defer the
budget/trigger policy decision, not to block defensive hardening.

- **A** — add Harden Runner to the AI workflows too (grows scope from 22
  jobs to ~40 jobs; still PR1).
- **B** — leave AI workflows alone (current design). Revisit in the
  separate paid-LLM policy change.

My pick: **B**. Keeps PR1 focused. The paid-LLM policy change is the
natural place to re-harden those workflows en bloc. Needs your call.

## Rollback

Each PR is reverted with a single `git revert`. No database migrations,
no state changes, no external services touched. Reverting PR1 restores
the existing (already-working) workflows; reverting PR2 removes the new
jobs and leaves the existing workflows unchanged.
