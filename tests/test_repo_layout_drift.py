"""Configuration and documentation must not name directories that do not exist.

The root ``pyproject.toml`` ruff ``exclude`` list carried ``"library"`` long
after the directory was removed, and the README's Repository Layout block
advertised it as "Curated library of 31 reusable agent skills".
"""

from __future__ import annotations

import re
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]


class TestRepoLayoutDrift(unittest.TestCase):
    def test_ruff_exclude_names_only_existing_paths(self) -> None:
        pyproject = (REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8")
        match = re.search(r"^exclude\s*=\s*\[(.*?)\]", pyproject, re.MULTILINE | re.DOTALL)
        self.assertIsNotNone(match, "root pyproject.toml must declare a ruff exclude list")
        entries = re.findall(r'"([^"]+)"', match.group(1))
        for entry in entries:
            if "*" in entry:
                continue
            self.assertTrue(
                (REPO_ROOT / entry).exists(),
                f"ruff exclude names '{entry}', which does not exist on disk",
            )

    def test_readme_layout_names_only_existing_directories(self) -> None:
        readme = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
        marker = "## Repository Layout"
        self.assertIn(marker, readme, "README must contain a Repository Layout section")
        # Anchor on the section: the README also contains an earlier ```text block
        # (the OpenEnv model-pipeline diagram) that must not be parsed as a layout.
        section = readme.split(marker, 1)[1]
        block = re.search(r"```text\n(.*?)```", section, re.DOTALL)
        self.assertIsNotNone(block, "Repository Layout must contain a ```text block")
        for line in block.group(1).splitlines():
            if not line.strip() or line.strip().startswith("#"):
                continue
            path = line.split()[0].rstrip("/")
            if not path or "<" in path or ">" in path:
                continue
            self.assertTrue(
                (REPO_ROOT / path).exists(),
                f"README layout lists '{path}', which does not exist on disk",
            )

    def test_dated_audits_are_consolidated(self) -> None:
        docs_root = REPO_ROOT / "docs"
        stragglers = [
            p.name
            for p in docs_root.glob("*.md")
            if re.search(r"(test-coverage-audit|security_audit|repo-audit)", p.name)
        ]
        self.assertEqual(
            stragglers,
            [],
            f"dated audit documents must live in docs/audits/, found {stragglers}",
        )
