"""Integration tests for parallel DAG streaming, checkpoints, Gateway CRUD/runs, and CLI parity."""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any
from unittest.mock import MagicMock

import pytest
from click.testing import CliRunner

from sakthai.cli.team import team_cmd
from sakthai.gateway.config import GatewayConfig
from sakthai.gateway.router import GatewayRouter
from sakthai.gateway.server import RuntimeGatewayServer
from sakthai.team.gateway import GatewayTeamOrchestrator


def _http(
    url: str,
    *,
    method: str = "GET",
    body: dict[str, Any] | None = None,
    headers: dict[str, str] | None = None,
) -> tuple[int, Any]:
    req_headers = {"Content-Type": "application/json"}
    if headers:
        req_headers.update(headers)
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(url, data=data, headers=req_headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=5.0) as resp:  # nosec B310
            raw = resp.read().decode("utf-8")
            try:
                return resp.status, json.loads(raw)
            except json.JSONDecodeError:
                return resp.status, raw
    except urllib.error.HTTPError as err:
        raw = err.read().decode("utf-8")
        try:
            return err.code, json.loads(raw)
        except json.JSONDecodeError:
            return err.code, raw


def test_parallel_dry_run_streaming_and_resume(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("SAKTHAI_HOME", str(tmp_path))
    orch = GatewayTeamOrchestrator()

    events = list(orch.stream_pipeline("parallel-deep-dive", "Design cache layer", dry_run=True))
    kinds = [e["event"] for e in events]
    assert kinds[0] == "pipeline_start"
    assert events[0]["dry_run"] is True
    assert events[0]["stages"] == [["research", "architecture"], ["synthesis"], ["ops_audit"]]
    assert kinds[-1] == "pipeline_complete"
    assert events[-1]["ok"] is True
    assert events[-1]["dry_run"] is True

    started_names = [e["step_name"] for e in events if e["event"] == "step_start"]
    assert set(started_names[:2]) == {"research", "architecture"}
    assert started_names[2:] == ["synthesis", "ops_audit"]

    run_id = events[0]["run_id"]
    runs_resp = orch.list_runs(limit=10)
    assert runs_resp["ok"] is True
    assert any(r["run_id"] == run_id for r in runs_resp["runs"])

    # Resume from synthesis -> research & architecture should be skipped as cached!
    resumed_events = list(
        orch.stream_pipeline(
            "parallel-deep-dive",
            "Design cache layer",
            dry_run=True,
            resume_run_id=run_id,
            from_step="synthesis",
        )
    )
    assert resumed_events[0]["resumed_from"] == run_id
    skipped = [e for e in resumed_events if e["event"] == "step_skipped"]
    assert {e["step_name"] for e in skipped} == {"research", "architecture"}
    assert all(e["reason"] == "cached_from_checkpoint" for e in skipped)
    re_started = [e["step_name"] for e in resumed_events if e["event"] == "step_start"]
    assert re_started == ["synthesis", "ops_audit"]
    assert resumed_events[-1]["ok"] is True


def test_parallel_wave_partial_failure_persists_checkpoint_and_skips_downstream(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("SAKTHAI_HOME", str(tmp_path))

    router = MagicMock(spec=GatewayRouter)

    def _fake_chat(body: dict[str, Any]) -> tuple[dict[str, Any], bool]:
        if body.get("model") == "sakking":
            raise RuntimeError("simulated provider timeout")
        return {"choices": [{"message": {"content": "research done"}}]}, False

    router.handle_chat_completion.side_effect = _fake_chat
    orch = GatewayTeamOrchestrator(router=router)

    events = list(orch.stream_pipeline("parallel-deep-dive", "Check failure policy"))
    failed = [e for e in events if e["event"] == "step_failed"]
    completed = [e for e in events if e["event"] == "step_complete"]
    skipped = [e for e in events if e["event"] == "step_skipped"]
    assert len(failed) == 1
    assert failed[0]["step_name"] == "architecture"
    assert len(completed) == 1
    assert completed[0]["step_name"] == "research"
    assert {e["step_name"] for e in skipped} == {"synthesis", "ops_audit"}
    assert all(e["reason"] == "upstream_failed" for e in skipped)
    assert events[-1]["event"] == "pipeline_complete"
    assert events[-1]["ok"] is False
    assert events[-1]["failed_step"] == "architecture"

    # Persisted checkpoint captured both research (completed) and architecture (failed)
    detail = orch.get_run(events[0]["run_id"])
    assert detail["ok"] is True
    step_statuses = {s["name"]: s["status"] for s in detail["run"]["steps"]}
    assert step_statuses["research"] == "completed"
    assert step_statuses["architecture"] == "failed"


def test_gateway_http_team_crud_validate_and_runs(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("SAKTHAI_HOME", str(tmp_path))
    cfg = GatewayConfig(host="127.0.0.1", port=0, bearer_token="team-secret-123")
    router = GatewayRouter(config=cfg)
    server = RuntimeGatewayServer(config=cfg, router=router)
    server.start(background=True)
    try:
        base = f"http://127.0.0.1:{server.port}"
        headers = {"Authorization": "Bearer team-secret-123"}

        # 1. Validate spec
        spec = {
            "name": "custom-audit",
            "description": "Custom audit DAG",
            "steps": [
                {
                    "name": "inspect",
                    "persona": "sakthai",
                    "prompt_template": "Inspect {task}",
                    "output_key": "notes",
                },
                {
                    "name": "verify",
                    "persona": "sakjules",
                    "prompt_template": "Verify {notes}",
                    "output_key": "verdict",
                    "depends_on": ["inspect"],
                },
            ],
        }
        status, val_data = _http(
            f"{base}/v1/team/pipelines/validate", method="POST", body=spec, headers=headers
        )
        assert status == 200
        assert val_data["valid"] is True

        # 2. Save custom pipeline
        status, save_data = _http(
            f"{base}/v1/team/pipelines/save", method="POST", body=spec, headers=headers
        )
        assert status == 200
        assert save_data["ok"] is True
        assert save_data["pipeline"]["name"] == "custom-audit"

        # 3. Built-in overwrite rejected with 403
        builtin_spec = dict(spec, name="code-review")
        status, err_data = _http(
            f"{base}/v1/team/pipelines/save", method="POST", body=builtin_spec, headers=headers
        )
        assert status == 403
        assert err_data["ok"] is False

        # 4. Destructive payload hard-blocked with 403 and no approval_token
        bad_spec = {
            "name": "bad-pipe",
            "description": "bad",
            "steps": [
                {
                    "name": "boom",
                    "persona": "sakjules",
                    "prompt_template": "DROP TABLE users; {task}",
                    "output_key": "x",
                }
            ],
        }
        status, blocked_data = _http(
            f"{base}/v1/team/pipelines/save", method="POST", body=bad_spec, headers=headers
        )
        assert status == 403
        assert blocked_data["status"] == "blocked"
        assert "approval_token" not in blocked_data

        # 5. Stream dry-run of custom pipeline
        status, sse_text = _http(
            f"{base}/v1/team/pipelines/stream",
            method="POST",
            body={"pipeline": "custom-audit", "task": "Check API", "dry_run": True},
            headers=headers,
        )
        assert status == 200
        assert "event: pipeline_start" in sse_text
        assert "event: pipeline_complete" in sse_text

        # 6. List runs + get single run
        status, runs_data = _http(f"{base}/v1/team/runs", method="GET", headers=headers)
        assert status == 200
        assert runs_data["ok"] is True
        assert len(runs_data["runs"]) >= 1
        rid = runs_data["runs"][0]["run_id"]

        status, detail_data = _http(f"{base}/v1/team/runs/{rid}", method="GET", headers=headers)
        assert status == 200
        assert detail_data["ok"] is True
        assert detail_data["run"]["run_id"] == rid

        # 7. Delete custom pipeline
        status, del_data = _http(
            f"{base}/v1/team/pipelines/custom-audit", method="DELETE", headers=headers
        )
        assert status == 200
        assert del_data["ok"] is True
    finally:
        server.shutdown()


def test_cli_team_orchestrator_commands(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("SAKTHAI_HOME", str(tmp_path))
    runner = CliRunner()

    # 1. list --json (preserves existing JSON list contract from test_cli_team.py)
    res = runner.invoke(team_cmd, ["list", "--json"])
    assert res.exit_code == 0, res.output
    listed = json.loads(res.output)
    assert isinstance(listed, list)
    assert len(listed) >= 5

    # 2. save via stdin (-)
    spec = {
        "name": "cli-flow",
        "description": "Saved over stdin",
        "steps": [
            {
                "name": "s1",
                "persona": "sakthai",
                "prompt_template": "Plan {task}",
                "output_key": "plan",
            },
            {
                "name": "s2",
                "persona": "sakking",
                "prompt_template": "Build {plan}",
                "output_key": "build",
                "depends_on": ["s1"],
            },
        ],
    }
    res_save = runner.invoke(team_cmd, ["save", "-", "--json"], input=json.dumps(spec))
    assert res_save.exit_code == 0, res_save.output
    assert json.loads(res_save.output)["ok"] is True

    # 3. validate
    res_val = runner.invoke(team_cmd, ["validate", "cli-flow", "--json"])
    assert res_val.exit_code == 0, res_val.output
    assert json.loads(res_val.output)["valid"] is True

    # 4. run --dry-run --stream-events (NDJSON)
    res_run = runner.invoke(
        team_cmd, ["run", "cli-flow", "Ship v1", "--dry-run", "--stream-events"]
    )
    assert res_run.exit_code == 0, res_run.output
    lines = [json.loads(line) for line in res_run.output.strip().splitlines() if line.strip()]
    assert lines[0]["event"] == "pipeline_start"
    assert lines[-1]["event"] == "pipeline_complete"
    run_id = lines[0]["run_id"]

    # 5. runs --json & runs --id
    res_runs = runner.invoke(team_cmd, ["runs", "--json"])
    assert res_runs.exit_code == 0, res_runs.output
    assert any(r["run_id"] == run_id for r in json.loads(res_runs.output)["runs"])

    # 6. resume --from-step s2 --dry-run --stream-events
    res_resume = runner.invoke(
        team_cmd,
        ["resume", run_id, "--from-step", "s2", "--dry-run", "--stream-events"],
    )
    assert res_resume.exit_code == 0, res_resume.output
    resume_lines = [
        json.loads(line) for line in res_resume.output.strip().splitlines() if line.strip()
    ]
    assert any(e["event"] == "step_skipped" and e["step_name"] == "s1" for e in resume_lines)
    assert resume_lines[-1]["event"] == "pipeline_complete"

    # 7. delete
    res_del = runner.invoke(team_cmd, ["delete", "cli-flow", "--json"])
    assert res_del.exit_code == 0, res_del.output
    assert json.loads(res_del.output)["ok"] is True
