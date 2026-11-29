"""Governance documents must agree with the persona roster on disk.

``HOUSE_OF_SAK.md`` once claimed five personas and stated that SakTan's
directory had been removed, while ``personas/saktan/`` held 331 files and the
root README claimed six personas online. This test pins the roster count to
disk so the two cannot drift apart again.
"""

from __future__ import annotations

import re
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
PERSONAS_DIR = REPO_ROOT / "personas"

# Documents that assert a persona count in prose.
COUNT_CLAIMING_DOCS = ("HOUSE_OF_SAK.md", "README.md", "docs/SOUL.md")

# Phrases that assert the roster size.
_COUNT_PATTERNS = (
    re.compile(r"\b(?P<n>Five|Six|seven|\d+)\s+personas\b", re.IGNORECASE),
    re.compile(r"\b(?P<n>\d+)\s+personas\s+(?:are|remain)\b", re.IGNORECASE),
)

_WORD_NUMBERS = {"five": 5, "six": 6, "seven": 7}


def _on_disk_persona_count() -> int:
    return sum(
        1 for slug in PERSONAS_DIR.iterdir() if slug.is_dir() and (slug / "SOUL.md").is_file()
    )


class TestDocsClaimsConsistency(unittest.TestCase):
    def test_on_disk_persona_count_is_six(self) -> None:
        self.assertEqual(_on_disk_persona_count(), 6)

    def test_governance_docs_agree_with_persona_roster(self) -> None:
        expected = _on_disk_persona_count()
        for rel in COUNT_CLAIMING_DOCS:
            path = REPO_ROOT / rel
            if not path.is_file():
                continue
            text = path.read_text(encoding="utf-8")
            for pattern in _COUNT_PATTERNS:
                for match in pattern.finditer(text):
                    raw = match.group("n")
                    number = _WORD_NUMBERS.get(raw.lower())
                    if number is None and raw.isdigit():
                        number = int(raw)
                    if number is None:
                        continue
                    self.assertEqual(
                        number,
                        expected,
                        f"{rel} claims {number} personas but {expected} exist on disk",
                    )

    def test_onboarding_has_no_placeholder_tokens(self) -> None:
        path = REPO_ROOT / "ONBOARDING.md"
        text = path.read_text(encoding="utf-8")
        for token in ("[Team Name]", "TODO"):
            self.assertNotIn(
                token,
                text,
                f"ONBOARDING.md still contains the placeholder {token!r}",
            )

    def test_adr_0001_status_is_accepted(self) -> None:
        path = REPO_ROOT / "docs" / "adr" / "ADR-0001-persona-package-duplication.md"
        text = path.read_text(encoding="utf-8")
        self.assertRegex(
            text,
            r"\*\*Status:\*\*\s*Accepted",
            "ADR-0001 still records a stale Status; the decision has been made",
        )

    def test_stale_plans_are_marked_superseded(self) -> None:
        stale = (
            "docs/superpowers/plans/2026-11-13-whole-repo-refactor.md",
            "docs/superpowers/plans/2026-11-16-update-every-readme.md",
        )
        for rel in stale:
            text = (REPO_ROOT / rel).read_text(encoding="utf-8")
            self.assertIn(
                "SUPERSEDED",
                text[:2000].upper(),
                f"{rel} must carry a superseded banner in its first 2000 characters",
            )

    def test_version_claims_match_pyproject(self) -> None:
        pyproject = (REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8")
        declared = re.search(r'^version\s*=\s*"([^"]+)"', pyproject, re.MULTILINE)
        self.assertIsNotNone(declared, "root pyproject.toml must declare a version")
        version = declared.group(1)

        readme = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn(
            f"version is `{version}`",
            readme,
            f"README must state the package version {version} from pyproject.toml",
        )
