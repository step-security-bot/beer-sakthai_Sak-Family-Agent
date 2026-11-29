#!/usr/bin/env python3
"""Compute the README's headline numbers from the tree.

The root README carried hand-maintained counts (skills, personas, tests,
workflows) that silently drifted from disk. This script derives them, writes
``docs/metrics-snapshot.json``, and ``--check`` fails when the committed
snapshot is stale — which is what CI should run.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
SNAPSHOT = REPO_ROOT / "docs" / "metrics-snapshot.json"
PERSONA_DIRS = ("sakthai", "saksee", "sakjules", "sakking", "saksit", "saktan")


def _count_skills(persona: str) -> int:
    base = REPO_ROOT / "personas" / persona / "skills"
    if not base.is_dir():
        return 0
    return sum(1 for _ in base.glob("*/SKILL.md"))


def collect() -> dict[str, object]:
    per_persona = {p: _count_skills(p) for p in PERSONA_DIRS}
    shared_base = REPO_ROOT / "personas" / "shared" / "skills"
    shared = sum(1 for _ in shared_base.glob("*/SKILL.md")) if shared_base.is_dir() else 0
    pytest_files = sum(1 for _ in (REPO_ROOT / "tests").rglob("*.py"))
    dashboard_suites = sum(
        1
        for p in (REPO_ROOT / "apps" / "sak_agent_dashboard").rglob("*.test.ts*")
        if "node_modules" not in p.parts and ".next" not in p.parts
    )
    workflows = sum(1 for p in (REPO_ROOT / ".github" / "workflows").glob("*.yml"))
    pyproject = (REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8")
    version_match = re.search(r'^version\s*=\s*"([^"]+)"', pyproject, re.MULTILINE)
    version = version_match.group(1) if version_match else "0.0.0"
    return {
        "personas": len(PERSONA_DIRS),
        "skills": sum(per_persona.values()),
        "shared_skills": shared,
        "per_persona_skills": per_persona,
        "pytest_files": pytest_files,
        "dashboard_suites": dashboard_suites,
        "workflows": workflows,
        "package_version": version,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="fail if the snapshot is stale")
    args = parser.parse_args()

    metrics = collect()
    payload = json.dumps(metrics, indent=2, sort_keys=True) + "\n"

    if args.check:
        if not SNAPSHOT.is_file():
            print(f"{SNAPSHOT} does not exist; run scripts/gen_readme_metrics.py")
            return 1
        if SNAPSHOT.read_text(encoding="utf-8") != payload:
            print("docs/metrics-snapshot.json is stale; re-run scripts/gen_readme_metrics.py")
            return 1
        print("docs/metrics-snapshot.json is up to date")
        return 0

    SNAPSHOT.parent.mkdir(parents=True, exist_ok=True)
    SNAPSHOT.write_text(payload, encoding="utf-8")
    print(f"wrote {SNAPSHOT.relative_to(REPO_ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
