"""Tests for Pull Request Preview workflow, SHA pinning, and permissions."""

from __future__ import annotations

from pathlib import Path

from scripts.lint_workflow_permissions import find_scalar_permissions

REPO_ROOT = Path(__file__).resolve().parents[1]
WORKFLOWS_DIR = REPO_ROOT / ".github" / "workflows"

ACTION_NAME = "rossjrw/pr-preview-action"


def test_pr_preview_workflow_retired() -> None:
    """Ensure pr-preview.yml is retired so gh-pages is never recreated."""
    preview_yml = WORKFLOWS_DIR / "pr-preview.yml"
    assert not preview_yml.exists(), "pr-preview.yml must remain retired (main-only branch policy)"


def test_no_gh_pages_pr_preview_in_any_workflow() -> None:
    """Ensure no active workflow invokes rossjrw/pr-preview-action or targets gh-pages."""
    for workflow_path in WORKFLOWS_DIR.glob("*.yml"):
        if workflow_path.name.endswith(".lock.yml"):
            continue
        content = workflow_path.read_text(encoding="utf-8")
        assert ACTION_NAME not in content, f"{workflow_path.name} still uses retired {ACTION_NAME}"
        assert "gh-pages" not in content, f"{workflow_path.name} still references gh-pages"


def test_workflow_permissions_remain_strict_mappings() -> None:
    """Ensure no scalar permissions are introduced across all workflows."""
    findings = find_scalar_permissions(WORKFLOWS_DIR)
    assert findings == [], f"Found scalar permissions: {findings}"
