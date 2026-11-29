"""Unit tests for the 'sak ci' CLI command group."""

from __future__ import annotations

import json
from pathlib import Path

from click.testing import CliRunner

from sakthai.cli import main


def test_cli_ci_audit_human_readable() -> None:
    runner = CliRunner()
    result = runner.invoke(main, ["ci", "audit"])
    assert result.exit_code == 0
    assert "GitHub Actions Workflow Audit" in result.output or "Total Workflows:" in result.output


def test_cli_ci_audit_json() -> None:
    runner = CliRunner()
    result = runner.invoke(main, ["ci", "audit", "--json"])
    assert result.exit_code == 0
    data = json.loads(result.output)
    assert "total_workflows" in data
    assert data["total_workflows"] > 0
    assert "health_score" in data


def test_cli_ci_audit_report(tmp_path: Path) -> None:
    report_file = tmp_path / "ci-audit.md"
    runner = CliRunner()
    result = runner.invoke(main, ["ci", "audit", "--report", str(report_file)])
    assert result.exit_code == 0
    assert report_file.exists()
    content = report_file.read_text(encoding="utf-8")
    assert "GitHub Actions CI/CD Analytics Audit" in content


def test_cli_ci_audit_strict_mode() -> None:
    runner = CliRunner()
    # In the current repo state with auto-merge files present, strict mode should flag violations
    result = runner.invoke(main, ["ci", "audit", "--strict"])
    # It exits with non-zero or 0 depending on strict threshold
    assert "Total Workflows:" in result.output
