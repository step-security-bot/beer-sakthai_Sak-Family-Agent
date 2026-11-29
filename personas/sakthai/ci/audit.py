"""Audit engine for repository GitHub Actions workflows and CI/CD pipelines."""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

import yaml

AUTO_MERGE_ACTIONS: set[str] = {
    "fastify/github-action-merge-dependabot",
    "reitermarkus/automerge",
    "casassg/auto-merge-bot",
    "BaharaJr/merge-pr",
    "desbo/merge-pr-action",
    "nicklegan/github-repo-self-approve-action",
    "ahmadnassri/action-dependabot-auto-merge",
    "halostatue/dependabot-automerge",
    "invi5H/dependabot-automerge",
}

COMMIT_SHA_PATTERN = re.compile(r"^[0-9a-f]{40}$")


@dataclass
class WorkflowAuditItem:
    """Individual workflow audit findings."""

    filename: str
    name: str
    path: str
    triggers: list[str] = field(default_factory=list)
    concurrency_group: str | None = None
    cancel_in_progress: bool | None = None
    has_harden_runner: bool = False
    unpinned_actions: list[str] = field(default_factory=list)
    auto_merge_detected: bool = False
    has_caching: bool = False
    permissions: dict[str, Any] | str | None = None
    issues: list[str] = field(default_factory=list)


@dataclass
class WorkflowAuditReport:
    """Consolidated CI/CD workflow audit report."""

    total_workflows: int = 0
    pr_workflows_count: int = 0
    schedule_workflows_count: int = 0
    push_workflows_count: int = 0
    workflow_dispatch_count: int = 0
    harden_runner_count: int = 0
    missing_harden_runner: list[str] = field(default_factory=list)
    unpinned_actions: list[dict[str, Any]] = field(default_factory=list)
    auto_merge_violations: list[dict[str, Any]] = field(default_factory=list)
    health_score: float = 100.0
    items: list[WorkflowAuditItem] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        """Convert report to dictionary format."""
        return asdict(self)

    def to_markdown(self) -> str:
        """Format report into full Markdown documentation."""
        grade = "A+"
        if self.health_score < 70.0:
            grade = "D"
        elif self.health_score < 80.0:
            grade = "C"
        elif self.health_score < 90.0:
            grade = "B"
        elif self.health_score < 96.0:
            grade = "A"

        md: list[str] = [
            "# GitHub Actions CI/CD Analytics Audit",
            "",
            "> **Executive Summary & Fleet Health Grade**",
            f"> - **Overall Health Score:** {self.health_score:.1f}% (Grade: **{grade}**)",
            f"> - **Total Workflows Audited:** {self.total_workflows}",
            f"> - **StepSecurity Harden-Runner Coverage:** {self.harden_runner_count}/{self.total_workflows} ({self.harden_runner_count / max(self.total_workflows, 1) * 100:.1f}%)",
            f"> - **Auto-Merge Policy Status:** {'VIOLATIONS DETECTED' if self.auto_merge_violations else '100% COMPLIANT (Manual Review Enforced)'}",
            "",
            "## 1. Trigger Distribution",
            "",
            "| Trigger Type | Count | Impact / Contention Profile |",
            "|---|---|---|",
            f"| `pull_request` | {self.pr_workflows_count} | High runner queue contention on commits |",
            f"| `schedule` (cron) | {self.schedule_workflows_count} | Periodic maintenance & health monitoring |",
            f"| `push` | {self.push_workflows_count} | Main branch continuous integration & deployment |",
            f"| `workflow_dispatch` | {self.workflow_dispatch_count} | On-demand manual operational triggers |",
            "",
            "## 2. Security & Compliance Findings",
            "",
        ]

        if self.auto_merge_violations:
            md.append("### ⚠️ Auto-Merge Policy Violations")
            md.append(
                "The repository strictly mandates that pull requests must never be auto-merged. "
                "The following workflows contain auto-merge commands or actions:"
            )
            for v in self.auto_merge_violations:
                md.append(f"- **{v['workflow']}**: {v['detail']}")
            md.append("")
        else:
            md.append("### ✅ Auto-Merge Policy: Clean")
            md.append("No active workflows execute `gh pr merge` or automated merge actions.")
            md.append("")

        if self.missing_harden_runner:
            md.append("### 🛡️ Missing StepSecurity Harden-Runner")
            md.append(f"{len(self.missing_harden_runner)} workflows lack egress network filtering:")
            for wf in sorted(self.missing_harden_runner):
                md.append(f"- `{wf}`")
            md.append("")
        else:
            md.append("### 🛡️ Harden-Runner Egress Security: 100% Coverage")
            md.append("All audited workflows enforce StepSecurity egress telemetry.")
            md.append("")

        md.extend(
            [
                "## 3. Workflow Catalog",
                "",
                "| Workflow File | Triggers | Concurrency | Harden-Runner | Auto-Merge Clean |",
                "|---|---|---|---|---|",
            ]
        )

        for item in sorted(self.items, key=lambda x: x.filename):
            trigs = ", ".join(f"`{t}`" for t in item.triggers) if item.triggers else "—"
            conc = f"`{item.concurrency_group}`" if item.concurrency_group else "—"
            hr = "✅" if item.has_harden_runner else "❌"
            am = "❌ Violation" if item.auto_merge_detected else "✅ Clean"
            md.append(f"| `{item.filename}` | {trigs} | {conc} | {hr} | {am} |")

        md.append("")
        return "\n".join(md)


def audit_workflow_file(workflow_path: Path) -> WorkflowAuditItem:
    """Audit a single YAML workflow file."""
    content = workflow_path.read_text(encoding="utf-8")
    filename = workflow_path.name

    try:
        data = yaml.safe_load(content)
        if not isinstance(data, dict):
            data = {}
    except Exception as exc:
        return WorkflowAuditItem(
            filename=filename,
            name=filename,
            path=str(workflow_path),
            issues=[f"YAML parsing error: {exc}"],
        )

    name = str(data.get("name", filename))

    # Extract triggers
    triggers: list[str] = []
    raw_on = data.get("on", data.get(True))
    if isinstance(raw_on, str):
        triggers = [raw_on]
    elif isinstance(raw_on, list):
        triggers = [str(t) for t in raw_on]
    elif isinstance(raw_on, dict):
        triggers = [str(k) for k in raw_on]

    # Extract concurrency
    concurrency = data.get("concurrency")
    concurrency_group: str | None = None
    cancel_in_progress: bool | None = None

    if isinstance(concurrency, str):
        concurrency_group = concurrency
    elif isinstance(concurrency, dict):
        concurrency_group = str(concurrency.get("group", ""))
        cancel_in_progress = bool(concurrency.get("cancel-in-progress", False))

    # Extract permissions
    permissions = data.get("permissions")

    # Step inspections
    has_harden_runner = False
    unpinned_actions: list[str] = []
    auto_merge_detected = False
    has_caching = "cache" in content.lower()

    # Search for auto-merge in plain text commands
    if "gh pr merge" in content or "merge-dependabot" in content or "automerge-action" in content:
        auto_merge_detected = True

    jobs = data.get("jobs", {})
    if isinstance(jobs, dict):
        for _job_id, job in jobs.items():
            if not isinstance(job, dict):
                continue
            steps = job.get("steps", [])
            if not isinstance(steps, list):
                continue
            for step in steps:
                if not isinstance(step, dict):
                    continue
                uses = step.get("uses")
                if isinstance(uses, str):
                    if "step-security/harden-runner" in uses:
                        has_harden_runner = True

                    # Check for auto-merge actions
                    action_name = uses.split("@")[0].strip()
                    if action_name in AUTO_MERGE_ACTIONS:
                        auto_merge_detected = True

                    # Check SHA pinning (ignore local action paths starting with ./)
                    if not uses.startswith("./") and "@" in uses:
                        ref = uses.split("@")[-1].split("#")[0].strip()
                        if not COMMIT_SHA_PATTERN.match(ref):
                            unpinned_actions.append(uses)

                run_cmd = step.get("run")
                if isinstance(run_cmd, str) and "gh pr merge" in run_cmd:
                    auto_merge_detected = True

    return WorkflowAuditItem(
        filename=filename,
        name=name,
        path=str(workflow_path),
        triggers=triggers,
        concurrency_group=concurrency_group,
        cancel_in_progress=cancel_in_progress,
        has_harden_runner=has_harden_runner,
        unpinned_actions=unpinned_actions,
        auto_merge_detected=auto_merge_detected,
        has_caching=has_caching,
        permissions=permissions,
    )


def audit_workflows(repo_root: Path) -> WorkflowAuditReport:
    """Audit all YAML workflows in .github/workflows directory."""
    workflows_dir = repo_root / ".github" / "workflows"
    if not workflows_dir.exists():
        return WorkflowAuditReport()

    workflow_files = sorted(list(workflows_dir.glob("*.yml")) + list(workflows_dir.glob("*.yaml")))

    items: list[WorkflowAuditItem] = []
    pr_count = 0
    schedule_count = 0
    push_count = 0
    dispatch_count = 0
    harden_runner_count = 0
    missing_harden_runner: list[str] = []
    unpinned_all: list[dict[str, Any]] = []
    auto_merge_violations: list[dict[str, Any]] = []

    for wf in workflow_files:
        item = audit_workflow_file(wf)
        items.append(item)

        if "pull_request" in item.triggers or "pull_request_target" in item.triggers:
            pr_count += 1
        if "schedule" in item.triggers:
            schedule_count += 1
        if "push" in item.triggers:
            push_count += 1
        if "workflow_dispatch" in item.triggers:
            dispatch_count += 1

        if item.has_harden_runner:
            harden_runner_count += 1
        else:
            missing_harden_runner.append(item.filename)

        if item.auto_merge_detected:
            auto_merge_violations.append(
                {
                    "workflow": item.filename,
                    "detail": "Workflow executes auto-merge action or gh pr merge command",
                }
            )

        for unpinned in item.unpinned_actions:
            unpinned_all.append(
                {
                    "workflow": item.filename,
                    "action": unpinned,
                }
            )

    total = len(items)
    # Calculate health score: 100 base
    # - Deduct 1.0 for each workflow without Harden-Runner
    # - Deduct 5.0 for each auto-merge violation
    # - Deduct 0.5 for each unpinned action
    score = 100.0
    if total > 0:
        hr_penalty = (len(missing_harden_runner) / total) * 30.0
        am_penalty = min(len(auto_merge_violations) * 5.0, 40.0)
        unpinned_penalty = min(len(unpinned_all) * 2.0, 20.0)
        score = max(0.0, 100.0 - hr_penalty - am_penalty - unpinned_penalty)

    return WorkflowAuditReport(
        total_workflows=total,
        pr_workflows_count=pr_count,
        schedule_workflows_count=schedule_count,
        push_workflows_count=push_count,
        workflow_dispatch_count=dispatch_count,
        harden_runner_count=harden_runner_count,
        missing_harden_runner=missing_harden_runner,
        unpinned_actions=unpinned_all,
        auto_merge_violations=auto_merge_violations,
        health_score=round(score, 2),
        items=items,
    )
