"""Unit tests for the CI workflow audit engine (personas.sakthai.ci.audit)."""

from __future__ import annotations

from pathlib import Path

from sakthai.ci.audit import (
    audit_workflow_file,
    audit_workflows,
)


def test_audit_workflow_item_parsing(tmp_path: Path) -> None:
    wf = tmp_path / "sample.yml"
    wf.write_text(
        """name: Sample Workflow
on:
  pull_request:
    types: [opened]

concurrency:
  group: sample-${{ github.ref }}
  cancel-in-progress: true

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - name: Harden Runner
        uses: step-security/harden-runner@aebdcf6156ab6691adf63218240e476564a1ed4c # v2.23.0
        with:
          egress-policy: audit
      - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
""",
        encoding="utf-8",
    )

    item = audit_workflow_file(wf)
    assert item.filename == "sample.yml"
    assert "pull_request" in item.triggers
    assert item.concurrency_group == "sample-${{ github.ref }}"
    assert item.has_harden_runner is True
    assert item.unpinned_actions == []
    assert item.auto_merge_detected is False


def test_audit_workflow_detects_auto_merge_and_missing_harden(tmp_path: Path) -> None:
    wf = tmp_path / "bad.yml"
    wf.write_text(
        """name: Bad Workflow
on:
  pull_request:

jobs:
  merge:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - name: Auto Merge
        run: gh pr merge --auto --squash
""",
        encoding="utf-8",
    )

    item = audit_workflow_file(wf)
    assert item.has_harden_runner is False
    assert item.auto_merge_detected is True
    assert len(item.unpinned_actions) >= 1
    assert "actions/checkout@v4" in item.unpinned_actions[0]


def test_audit_workflows_aggregate_report(tmp_path: Path) -> None:
    wf_dir = tmp_path / ".github" / "workflows"
    wf_dir.mkdir(parents=True)

    (wf_dir / "pr.yml").write_text(
        """name: PR
on: [pull_request]
concurrency:
  group: pr
jobs:
  run:
    runs-on: ubuntu-latest
    steps:
      - uses: step-security/harden-runner@aebdcf6156ab6691adf63218240e476564a1ed4c
      - run: echo ok
""",
        encoding="utf-8",
    )

    report = audit_workflows(tmp_path)
    assert report.total_workflows == 1
    assert report.pr_workflows_count == 1
    assert report.harden_runner_count == 1
    assert report.auto_merge_violations == []
    assert report.health_score >= 90.0

    data = report.to_dict()
    assert data["total_workflows"] == 1
    assert "pr_workflows_count" in data

    md = report.to_markdown()
    assert "# GitHub Actions CI/CD Analytics Audit" in md
    assert "pull_request" in md
