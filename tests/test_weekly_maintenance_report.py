from __future__ import annotations

from pathlib import Path

from scripts.weekly_maintenance_report import render_maintenance_report

REPO_ROOT = Path(__file__).resolve().parent.parent


def test_render_maintenance_report_lists_active_tasks_and_open_milestones() -> None:
    plan = """# Master Plan
## Open Backlog
### CLI Roadmap
- [ ] Add JSON output
- [/] Fix startup speed
- [x] Completed task
### Maintainer blockers
- [ ] Remove duplicate required check
"""
    milestones = [
        {
            "number": 4,
            "title": "CLI v1\n<script>",
            "open_issues": 3,
        }
    ]

    report = render_maintenance_report(plan, milestones)

    assert "**Open items:** 3 (2 pending, 1 in progress)" in report
    assert "CLI Roadmap" in report
    assert "Add JSON output" in report
    assert "Fix startup speed" in report
    assert "Completed task" not in report
    assert "Remove duplicate required check" in report
    assert "**Open GitHub milestones:** 1" in report
    assert "#4 · CLI v1 &lt;script&gt; — 3 open issues" in report


def test_render_maintenance_report_handles_empty_backlog_and_milestones() -> None:
    report = render_maintenance_report("# Master Plan\n- [x] Completed\n", [])

    assert "**Open items:** 0 (0 pending, 0 in progress)" in report
    assert "No active PLAN.md checklist items." in report
    assert "**Open GitHub milestones:** 0" in report
    assert "No open GitHub milestones." in report


def test_render_maintenance_report_distinguishes_unavailable_milestones() -> None:
    report = render_maintenance_report("# Master Plan\n", None)

    assert "**Open GitHub milestones:** unavailable (API request failed)." in report
    assert "No open GitHub milestones." not in report


def test_weekly_workflow_publishes_backlog_and_milestone_report() -> None:
    workflow = (REPO_ROOT / ".github" / "workflows" / "weekly-maintenance.yml").read_text(
        encoding="utf-8"
    )

    assert "milestones?state=open&per_page=100" in workflow
    assert "scripts/weekly_maintenance_report.py" in workflow
    assert '>> "$GITHUB_STEP_SUMMARY"' in workflow
    assert 'echo "null" > "$RUNNER_TEMP/open-milestones.json"' in workflow
    assert "100% Grade A+" not in workflow
