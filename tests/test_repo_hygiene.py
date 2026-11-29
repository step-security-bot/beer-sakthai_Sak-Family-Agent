"""Verify repository hygiene: no committed scratch directories (.manus, profiles, apps/*/.agents)."""

from __future__ import annotations

import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
FORBIDDEN_PATHS = (
    REPO_ROOT / ".manus",
    REPO_ROOT / "profiles",
    REPO_ROOT / "apps" / "agent_workflow_framework",
    REPO_ROOT / "apps" / "sak_agent_dashboard" / ".agents",
    REPO_ROOT / "apps" / "sak_agent_dashboard" / "workflow_engine" / ".agents",
)


class TestRepoHygiene(unittest.TestCase):
    def test_no_forbidden_scratch_directories_exist(self) -> None:
        for path in FORBIDDEN_PATHS:
            with self.subTest(path=str(path.relative_to(REPO_ROOT))):
                self.assertFalse(
                    path.exists(),
                    f"Ephemeral scratch path {path.relative_to(REPO_ROOT)} must not exist in the repository",
                )

    def test_root_agents_dir_contains_only_project_rules(self) -> None:
        agents_dir = REPO_ROOT / ".agents"
        self.assertTrue(agents_dir.is_dir())
        items = {p.name for p in agents_dir.iterdir()}
        self.assertIn("AGENTS.md", items)
        self.assertTrue(items.issubset({"AGENTS.md", "environment.json", "skills"}))

    def test_gitignore_blocks_subproject_agents_and_workflow_runs(self) -> None:
        gitignore = (REPO_ROOT / ".gitignore").read_text(encoding="utf-8")
        self.assertIn("apps/*/.agents/", gitignore)
        self.assertIn(".workflow_runs/", gitignore)

    def test_readme_documents_the_real_canonical_package_path(self) -> None:
        readme = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("personas/sakthai/", readme)
        self.assertNotIn("personas/sakthai/sakthai/", readme)

    def test_copilot_instructions_alignment(self) -> None:
        copilot_path = REPO_ROOT / ".github" / "copilot-instructions.md"
        self.assertTrue(copilot_path.is_file())
        text = copilot_path.read_text(encoding="utf-8")
        self.assertNotIn("sakthai-agent-v2", text)
        self.assertNotIn("fail_under = 85", text)
        self.assertIn("personas/sakthai", text)
        self.assertIn("--cov-fail-under=96", text)


def test_no_root_scratch_artifacts() -> None:
    """No PR bodies or scratch text files at the repository root.

    ``pr_description.txt`` (2,353 bytes) was a leftover PR body committed at the
    root. Anything matching these patterns is scratch, not source.
    """
    forbidden = ("pr_description.txt", "*.tmp", "*.bak", "scratch*.md")
    for pattern in forbidden:
        matches = REPO_ROOT.glob(pattern)
        assert not list(matches), f"scratch artifact at repository root: {pattern}"


if __name__ == "__main__":
    unittest.main()
