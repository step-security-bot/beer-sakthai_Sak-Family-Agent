"""Tests for team run checkpoint persistence, redaction, pruning, and step resume."""

from __future__ import annotations

from pathlib import Path

import pytest

from sakthai.team.builtin_pipelines import BUILTIN_PIPELINES
from sakthai.team.checkpoints import (
    MAX_CHECKPOINT_STEP_CHARS,
    MAX_RETAINED_RUNS,
    CheckpointStore,
    prepare_resume_context,
)
from sakthai.team.models import RunCheckpoint
from sakthai.team.registry import serialize_pipeline


def _make_checkpoint(
    run_id: str = "teamrun-abcdef1234",
    *,
    status: str = "failed",
    output: str = "step output",
    updated_at: str = "2026-12-02T10:00:00Z",
) -> RunCheckpoint:
    defn = BUILTIN_PIPELINES["parallel-deep-dive"]
    return RunCheckpoint(
        run_id=run_id,
        pipeline_name=defn.name,
        task="Evaluate architecture",
        dry_run=True,
        status=status,
        started_at="2026-12-02T09:59:00Z",
        updated_at=updated_at,
        total_duration_ms=150.0,
        total_tokens=120,
        context={
            "task": "Evaluate architecture",
            "research_findings": output,
            "tech_design": "arch notes",
        },
        steps=[
            {
                "index": 0,
                "name": "research",
                "persona": "saksee",
                "output_key": "research_findings",
                "status": "completed",
                "output": output,
            },
            {
                "index": 1,
                "name": "architecture",
                "persona": "sakking",
                "output_key": "tech_design",
                "status": "completed",
                "output": "arch notes",
            },
            {
                "index": 2,
                "name": "synthesis",
                "persona": "sakthai",
                "output_key": "roadmap",
                "status": "failed",
                "error": "rate limit",
                "output": "",
            },
            {
                "index": 3,
                "name": "ops_audit",
                "persona": "saktan",
                "output_key": "ops_signoff",
                "status": "skipped",
                "output": "",
            },
        ],
        pipeline_snapshot=serialize_pipeline(defn),
    )


def test_save_load_and_list_runs(tmp_path: Path) -> None:
    store = CheckpointStore(home=tmp_path)
    cp1 = _make_checkpoint("teamrun-0000000001", updated_at="2026-12-02T10:00:00Z")
    cp2 = _make_checkpoint(
        "teamrun-0000000002", status="completed", updated_at="2026-12-02T10:05:00Z"
    )
    store.save(cp1)
    store.save(cp2)

    loaded = store.load("teamrun-0000000001")
    assert loaded.run_id == "teamrun-0000000001"
    assert loaded.pipeline_name == "parallel-deep-dive"

    runs = store.list_runs(limit=10)
    assert len(runs) == 2
    assert runs[0]["run_id"] == "teamrun-0000000002"
    assert runs[1]["run_id"] == "teamrun-0000000001"


@pytest.mark.parametrize("bad_id", ["../evil", "teamrun-../../etc", "invalid", "teamrun-XYZ"])
def test_invalid_run_id_rejected(tmp_path: Path, bad_id: str) -> None:
    store = CheckpointStore(home=tmp_path)
    with pytest.raises(ValueError, match="Invalid run_id"):
        store.load(bad_id)
    with pytest.raises(ValueError, match="Invalid run_id"):
        store.save(_make_checkpoint(run_id=bad_id))


def test_redaction_and_truncation(tmp_path: Path) -> None:
    store = CheckpointStore(home=tmp_path)
    huge_secret = "sk-1234567890abcdef1234567890 " + ("A" * (MAX_CHECKPOINT_STEP_CHARS + 500))
    cp = _make_checkpoint("teamrun-aabbccdd11", output=huge_secret)
    store.save(cp)

    loaded = store.load("teamrun-aabbccdd11")
    assert "sk-1234567890abcdef1234567890" not in loaded.context["research_findings"]
    assert "sk-1234567890abcdef1234567890" not in str(loaded.steps[0]["output"])
    assert len(loaded.context["research_findings"]) <= MAX_CHECKPOINT_STEP_CHARS + 32


def test_retention_pruning(tmp_path: Path) -> None:
    store = CheckpointStore(home=tmp_path)
    for i in range(MAX_RETAINED_RUNS + 5):
        cp = _make_checkpoint(
            run_id=f"teamrun-{i:010x}",
            updated_at=f"2026-12-02T{i // 60:02d}:{i % 60:02d}:00Z",
        )
        store.save(cp)

    files = list((tmp_path / "team_runs").glob("*.json"))
    assert len(files) == MAX_RETAINED_RUNS


def test_prepare_resume_from_failed_and_explicit_step() -> None:
    cp = _make_checkpoint("teamrun-1122334455")

    # Auto-select first failed step (synthesis) + downstream (ops_audit)
    defn, ctx, to_run = prepare_resume_context(cp)
    assert defn.name == "parallel-deep-dive"
    assert to_run == {"synthesis", "ops_audit"}
    assert ctx["research_findings"] == "step output"
    assert ctx["tech_design"] == "arch notes"
    assert "roadmap" not in ctx

    # Explicit from_step="research" re-runs research + synthesis + ops_audit, keeps architecture
    _, ctx2, to_run2 = prepare_resume_context(cp, from_step="research")
    assert to_run2 == {"research", "synthesis", "ops_audit"}
    assert "research_findings" not in ctx2
    assert ctx2["tech_design"] == "arch notes"

    with pytest.raises(ValueError, match="Unknown step"):
        prepare_resume_context(cp, from_step="nonexistent")
