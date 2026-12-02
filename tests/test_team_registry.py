"""Tests for custom pipeline registry, path safety, secret redaction, and guardrails."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from sakthai.team.engine import get_pipeline
from sakthai.team.registry import (
    PipelineBlockedError,
    delete_custom_pipeline,
    get_pipeline_by_name,
    list_all_pipelines,
    parse_pipeline_payload,
    save_custom_pipeline,
    serialize_pipeline,
)


def _sample_spec(name: str = "my-custom-flow") -> dict[str, object]:
    return {
        "name": name,
        "description": "Custom parallel audit flow",
        "fail_fast": True,
        "steps": [
            {
                "name": "analyze",
                "persona": "sakthai",
                "prompt_template": "Analyze {task}",
                "output_key": "analysis",
                "parallel_group": "scan",
            },
            {
                "name": "sec_scan",
                "persona": "sakjules",
                "prompt_template": "Security scan for {task}",
                "output_key": "security",
                "parallel_group": "scan",
            },
            {
                "name": "summarize",
                "persona": "saksee",
                "prompt_template": "Combine {analysis} and {security}",
                "output_key": "summary",
                "depends_on": ["analyze", "sec_scan"],
            },
        ],
    }


def test_save_list_get_delete_custom_pipeline(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("SAKTHAI_HOME", str(tmp_path))
    saved = save_custom_pipeline(_sample_spec(), home=tmp_path)
    assert saved.name == "my-custom-flow"
    assert saved.source == "custom"

    on_disk = tmp_path / "pipelines" / "my-custom-flow.json"
    assert on_disk.is_file()

    all_pipes = list_all_pipelines(home=tmp_path)
    names = [p.name for p in all_pipes]
    assert "code-review" in names
    assert "my-custom-flow" in names
    custom_entry = next(p for p in all_pipes if p.name == "my-custom-flow")
    assert custom_entry.source == "custom"

    loaded = get_pipeline_by_name("my-custom-flow", home=tmp_path)
    assert loaded.name == "my-custom-flow"
    assert loaded.steps[2].depends_on == ("analyze", "sec_scan")

    # get_pipeline in engine.py also resolves from custom registry
    via_engine = get_pipeline("my-custom-flow")
    assert via_engine.name == "my-custom-flow"

    deleted = delete_custom_pipeline("my-custom-flow", home=tmp_path)
    assert deleted is True
    assert not on_disk.exists()
    assert delete_custom_pipeline("my-custom-flow", home=tmp_path) is False


def test_builtin_immutability(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="Cannot modify built-in pipeline"):
        save_custom_pipeline(_sample_spec(name="code-review"), home=tmp_path)

    with pytest.raises(ValueError, match="Cannot modify built-in pipeline"):
        delete_custom_pipeline("code-review", home=tmp_path)


@pytest.mark.parametrize("bad_slug", ["../escape", "a/b", "", "BAD_UPPER", ".hidden"])
def test_path_traversal_rejected(tmp_path: Path, bad_slug: str) -> None:
    spec = _sample_spec(name=bad_slug)
    with pytest.raises(ValueError):
        save_custom_pipeline(spec, home=tmp_path)
    with pytest.raises(ValueError):
        delete_custom_pipeline(bad_slug, home=tmp_path)


def test_secret_redaction_and_guardrail_hard_block(tmp_path: Path) -> None:
    secret_spec = {
        "name": "secret-flow",
        "description": "Contains token sk-1234567890abcdef1234567890",
        "steps": [
            {
                "name": "step1",
                "persona": "sakthai",
                "prompt_template": "Check key sk-1234567890abcdef1234567890 for {task}",
                "output_key": "out",
            }
        ],
    }
    saved = save_custom_pipeline(secret_spec, home=tmp_path)
    assert "sk-1234567890abcdef1234567890" not in saved.description
    assert "sk-1234567890abcdef1234567890" not in saved.steps[0].prompt_template
    disk_text = (tmp_path / "pipelines" / "secret-flow.json").read_text(encoding="utf-8")
    assert "sk-1234567890abcdef1234567890" not in disk_text

    destructive_spec = {
        "name": "evil-flow",
        "description": "Destructive template",
        "steps": [
            {
                "name": "wipe",
                "persona": "sakjules",
                "prompt_template": "Run rm -rf / --no-preserve-root on {task}",
                "output_key": "wiped",
            }
        ],
    }
    with pytest.raises(PipelineBlockedError) as exc_info:
        save_custom_pipeline(destructive_spec, home=tmp_path)
    assert exc_info.value.reason
    assert not (tmp_path / "pipelines" / "evil-flow.json").exists()


def test_yaml_and_json_roundtrip(tmp_path: Path) -> None:
    spec = _sample_spec("yaml-flow")
    yaml_text = """
name: yaml-flow
description: YAML imported flow
steps:
  - name: first
    persona: sakthai
    prompt_template: "Review {task}"
    output_key: first_out
"""
    parsed_yaml = parse_pipeline_payload(yaml_text, fmt="yaml")
    assert parsed_yaml["name"] == "yaml-flow"

    parsed_json = parse_pipeline_payload(json.dumps(spec), fmt="json")
    assert parsed_json["name"] == "yaml-flow"

    saved = save_custom_pipeline(spec, home=tmp_path)
    serialized = serialize_pipeline(saved)
    assert serialized["source"] == "custom"
    assert serialized["fail_fast"] is True
    assert serialized["stages"] == [["analyze", "sec_scan"], ["summarize"]]
    assert serialized["resolved_dependencies"]["summarize"] == ["analyze", "sec_scan"]
    assert serialized["steps"][2]["depends_on"] == ["analyze", "sec_scan"]
