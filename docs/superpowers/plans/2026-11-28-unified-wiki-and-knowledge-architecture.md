# Unified Wiki & Knowledge Architecture Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Implement the 4-Pillar Unified Wiki & Knowledge Architecture for the House of Sak monorepo: (1) CLI `sak wiki` suite and broken link validator, (2) documentation and navigation taxonomy overhaul (7-tier sidebar, standardized canonical wikilinks `[[Display Text|Target-Page]]`), (3) event-driven bidirectional synchronization via `.github/workflows/wiki-reverse-sync.yml` on `gollum` event and hardened forward sync, and (4) integrated Karpathy-style LLM Knowledge Base (`docs/knowledge-base/`).

**Architecture:**
- **CLI Suite:** `personas/sakthai/cli/wiki.py` registered as `wiki_cmd` in `personas/sakthai/cli/__init__.py`. Commands: `init`, `lint`, `sync`, `status`, `ingest`, `query`. Synchronized across all 6 personas via `scripts/sync_personas.py`.
- **Link Integrity Validator:** In `scripts/sync_wiki.py` with `--lint` flag, validating against all pages, anchors, and assets in `docs/`.
- **Navigation & Docs:** `docs/_Sidebar.md` and `docs/Home.md` reorganized into 7-tier taxonomy:
  1. 🏠 Core & Architecture
  2. 👥 The 6 Agent Personas
  3. 🛠️ CLI & Runtime Operations
  4. 🔄 Agent Workflows & Life Cycle
  5. 🧠 Persistent Memory & Knowledge Base
  6. 🛡️ Security, CI/CD & Governance
  7. 📊 Ecosystem, Hugging Face & Community
- **Bidirectional CI/CD:**
  - Forward: `.github/workflows/wiki-sync.yml` with preflight `python scripts/sync_wiki.py --lint`.
  - Reverse: `.github/workflows/wiki-reverse-sync.yml` triggered on `gollum` events, converting wikilinks to repository markdown, and emitting Pull Requests for Beer's review.
- **LLM Knowledge Base:** `docs/knowledge-base/` with `SCHEMA.md`, `index.md`, `log.md`, `raw/`, `entities/`, `concepts/`, and `queries/`.

**Tech Stack:** Python 3.11+, Click, Pytest, GitHub Actions, StepSecurity Harden-Runner, Gollum Wikilinks, Markdown.

---

### Task 1: CLI 'sak wiki' Command Suite & Link Integrity Validator

**Files:**
- Create: `personas/sakthai/cli/wiki.py`
- Modify: `personas/sakthai/cli/__init__.py`
- Modify: `scripts/sync_wiki.py`
- Create: `tests/test_cli_wiki.py`
- Modify: `tests/test_sync_wiki.py`
- Synchronize: `scripts/sync_personas.py`

- [ ] **Step 1: Author failing unit tests for `sak wiki` and `sync_wiki.py --lint`**
- [ ] **Step 2: Implement `personas/sakthai/cli/wiki.py` and register in `personas/sakthai/cli/__init__.py`**
- [ ] **Step 3: Implement broken wikilink validator in `scripts/sync_wiki.py` with `--lint`**
- [ ] **Step 4: Sync across all 6 personas and verify tests pass**

---

### Task 2: Docs & Navigation Taxonomy Overhaul

**Files:**
- Modify: `docs/_Sidebar.md`
- Modify: `docs/Home.md`
- Audit & Standardize: `docs/*.md` wikilinks to canonical `[[Display Text|Target-Page]]`
- Test: `uv run sakthai wiki lint` / `python3 scripts/sync_wiki.py --lint`

- [ ] **Step 1: Restructure `docs/_Sidebar.md` into the 7-tier taxonomy**
- [ ] **Step 2: Restructure `docs/Home.md` with rich cards, persona SVGs, and architecture links**
- [ ] **Step 3: Audit all files in `docs/` and convert malformed links to canonical syntax**
- [ ] **Step 4: Run `sakthai wiki lint` and verify 0 broken links and 0 orphaned pages**

---

### Task 3: Bidirectional CI/CD Workflows (`gollum` & Forward Sync)

**Files:**
- Modify: `.github/workflows/wiki-sync.yml`
- Create: `.github/workflows/wiki-reverse-sync.yml`
- Modify: `tests/test_workflow_cache_hygiene.py`

- [ ] **Step 1: Harden `.github/workflows/wiki-sync.yml` with preflight validation**
- [ ] **Step 2: Author `.github/workflows/wiki-reverse-sync.yml` with StepSecurity and PR creation**
- [ ] **Step 3: Author tests in `tests/test_workflow_cache_hygiene.py` validating workflow integrity**
- [ ] **Step 4: Verify workflow audits (`audit_workflow_concurrency.py`, `zizmor`)**

---

### Task 4: LLM Knowledge Base Integration & Full Verification

**Files:**
- Create: `docs/knowledge-base/SCHEMA.md`
- Create: `docs/knowledge-base/index.md`
- Create: `docs/knowledge-base/log.md`
- Create: `docs/knowledge-base/entities/.gitkeep`
- Create: `docs/knowledge-base/concepts/.gitkeep`
- Create: `docs/knowledge-base/queries/.gitkeep`
- Create: `docs/knowledge-base/raw/.gitkeep`
- Test: All quality gates

- [ ] **Step 1: Scaffold `docs/knowledge-base/` with schema and initial catalog**
- [ ] **Step 2: Verify CLI `sak wiki ingest`, `query`, `status` on `docs/knowledge-base/`**
- [ ] **Step 3: Run full verification suite (pytest $\ge 96\%$, ruff, mypy, bandit, zizmor, audits)**
- [ ] **Step 4: Commit, push to `feat/unified-wiki-and-knowledge-architecture`, open PR for Beer's review**
