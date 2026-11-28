"""Tests for sakthai.cli.hf — info, download, validate-card, scaffold-card."""

from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
from click.testing import CliRunner

from sakthai.cli import main


@pytest.fixture(autouse=True)
def _isolated_home(sakthai_home: Path) -> Path:
    return sakthai_home


@pytest.fixture
def runner() -> CliRunner:
    return CliRunner()


def test_hf_info_cmd(runner: CliRunner) -> None:
    mock_info = MagicMock()
    mock_info.id = "Nanthasit/sakthai-test"
    mock_info.downloads = 100
    mock_info.likes = 10
    mock_info.tags = ["safetensors", "sakthai"]

    with patch("sakthai.hf._hub") as mock_hub:
        mock_hub.return_value.model_info.return_value = mock_info
        result = runner.invoke(main, ["hf", "info", "Nanthasit/sakthai-test"])
        assert result.exit_code == 0
        assert "Nanthasit/sakthai-test" in result.output
        assert "downloads: 100" in result.output


def test_hf_download_cmd(runner: CliRunner, tmp_path: Path) -> None:
    with patch("sakthai.hf._hub") as mock_hub:
        mock_hub.return_value.snapshot_download.return_value = str(tmp_path / "mocked_dir")
        result = runner.invoke(main, ["hf", "download", "Nanthasit/sakthai-test"])
        assert result.exit_code == 0
        assert "mocked_dir" in result.output


def test_hf_validate_card_cli_valid(runner: CliRunner, tmp_path: Path) -> None:
    card_path = tmp_path / "README.md"
    card_path.write_text(
        "---\npretty_name: Thai Data\nlicense: apache-2.0\ntask_categories:\n- text-generation\nlanguage:\n- th\ntags:\n- nlp\n---\n# Title\n",
        encoding="utf-8",
    )

    # Human-readable stdout
    res = runner.invoke(main, ["hf", "validate-card", str(card_path)])
    assert res.exit_code == 0
    assert "VALID" in res.output
    assert "dataset" in res.output

    # JSON stdout
    res_json = runner.invoke(main, ["hf", "validate-card", str(card_path), "--json"])
    assert res_json.exit_code == 0
    data = json.loads(res_json.output)
    assert data["valid"] is True
    assert data["card_type"] == "dataset"


def test_hf_validate_card_cli_invalid(runner: CliRunner, tmp_path: Path) -> None:
    bad_card = tmp_path / "bad.md"
    bad_card.write_text("# No YAML frontmatter\n", encoding="utf-8")

    # Human-readable stderr / exit code 1
    res = runner.invoke(main, ["hf", "validate-card", str(bad_card)])
    assert res.exit_code == 1
    assert "INVALID" in res.output

    # JSON output / exit code 1
    res_json = runner.invoke(main, ["hf", "validate-card", str(bad_card), "--json"])
    assert res_json.exit_code == 1
    data = json.loads(res_json.output)
    assert data["valid"] is False
    assert len(data["errors"]) > 0


def test_hf_scaffold_card_cli(runner: CliRunner, tmp_path: Path) -> None:
    # Stdout generation
    res = runner.invoke(
        main,
        [
            "hf",
            "scaffold-card",
            "--type",
            "dataset",
            "--preset",
            "instruction-tuning",
            "--title",
            "Thai SFT Corpus",
            "--license",
            "mit",
        ],
    )
    assert res.exit_code == 0
    assert "pretty_name: Thai SFT Corpus" in res.output
    assert "license: mit" in res.output

    # Output to file
    out_file = tmp_path / "gen" / "README.md"
    res_file = runner.invoke(
        main,
        [
            "hf",
            "scaffold-card",
            "--type",
            "space",
            "--preset",
            "gradio-demo",
            "--title",
            "Thai Space",
            "-o",
            str(out_file),
        ],
    )
    assert res_file.exit_code == 0
    assert "Scaffolded space card (gradio-demo) successfully" in res_file.output
    assert out_file.exists()
    assert "sdk: gradio" in out_file.read_text(encoding="utf-8")

    # JSON flag
    res_json = runner.invoke(
        main,
        [
            "hf",
            "scaffold-card",
            "--type",
            "model",
            "--preset",
            "text-generation",
            "--title",
            "Thai LLM",
            "--json",
        ],
    )
    assert res_json.exit_code == 0
    data = json.loads(res_json.output)
    assert data["valid"] is True
    assert data["repo_type"] == "model"
    assert data["title"] == "Thai LLM"
