"""Regression tests for whole-branch code review findings and CLI/team coverage."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any
from unittest.mock import MagicMock

import pytest
from click.testing import CliRunner

from sakthai.cli.team import team_cmd
from sakthai.team.checkpoints import CheckpointStore, prepare_resume_context
from sakthai.team.dag import validate_pipeline
from sakthai.team.engine import load_pipeline_from_dict, run_pipeline
from sakthai.team.gateway import GatewayTeamOrchestrator
from sakthai.team.models import PipelineDefinition, PipelineStep, RunCheckpoint
from sakthai.team.registry import (
    PipelineBlockedError,
    get_pipeline_by_name,
    list_all_pipelines,
    save_custom_pipeline,
)


def test_single_step_wave_yields_step_start_and_tokens_live_before_completion(
    tmp_path: Path,
) -> None:
    """Critical #2: single-step wave must stream step_start & step_token live, not buffered."""
    release_step = False
    events_seen_before_release: list[str] = []

    def _streaming_chat(payload: dict[str, Any]):
        def _gen():
            yield 'data: {"choices":[{"delta":{"content":"hello "}}]}\n\n'
            assert release_step, "step_start and first token must be yielded before LLM finishes"
            yield 'data: {"choices":[{"delta":{"content":"world"}}]}\n\n'
            yield "data: [DONE]\n\n"

        return _gen(), True

    router = MagicMock()
    router.handle_chat_completion.side_effect = _streaming_chat
    store = CheckpointStore(home=tmp_path)
    orch = GatewayTeamOrchestrator(router=router, checkpoint_store=store)

    gen = orch.stream_pipeline("daily-sync", "Check live streaming", save_checkpoint=False)
    ev1 = next(gen)
    ev2 = next(gen)
    ev3 = next(gen)
    events_seen_before_release.extend([ev1["event"], ev2["event"], ev3["event"]])

    assert events_seen_before_release == ["pipeline_start", "step_start", "step_token"]
    assert ev3["token"] == "hello "

    release_step = True
    remaining = list(gen)
    assert any(e["event"] == "step_complete" and e["output"] == "hello world" for e in remaining)


def test_resume_from_step_rejects_failed_ancestor_and_never_fabricates_completed(
    tmp_path: Path,
) -> None:
    """Critical #3: resuming from a step whose ancestor failed must raise ValueError."""
    checkpoint = RunCheckpoint(
        run_id="teamrun-1122334455",
        pipeline_name="code-review",
        task="Audit auth",
        dry_run=True,
        status="failed",
        started_at="2026-12-02T10:00:00Z",
        updated_at="2026-12-02T10:01:00Z",
        context={"task": "Audit auth", "scope": "scoped ok"},
        steps=[
            {
                "index": 0,
                "name": "scope",
                "persona": "sakthai",
                "status": "completed",
                "output": "scoped ok",
            },
            {
                "index": 1,
                "name": "review",
                "persona": "saksee",
                "status": "failed",
                "error": "timeout",
            },
            {
                "index": 2,
                "name": "verification",
                "persona": "sakjules",
                "status": "skipped",
                "output": "",
            },
        ],
    )

    with pytest.raises(ValueError, match="upstream dependency 'review'"):
        prepare_resume_context(checkpoint, from_step="verification")

    # Parallel sibling failure: resuming 'research' when sibling 'architecture' failed
    # must include failed sibling 'architecture' in steps_to_run instead of marking it completed.
    parallel_cp = RunCheckpoint(
        run_id="teamrun-2233445566",
        pipeline_name="parallel-deep-dive",
        task="Parallel task",
        dry_run=True,
        status="failed",
        started_at="2026-12-02T10:00:00Z",
        updated_at="2026-12-02T10:01:00Z",
        context={"task": "Parallel task", "research_findings": "ok"},
        steps=[
            {
                "index": 0,
                "name": "research",
                "persona": "saksee",
                "status": "completed",
                "output": "ok",
            },
            {
                "index": 1,
                "name": "architecture",
                "persona": "sakking",
                "status": "failed",
                "error": "boom",
            },
            {
                "index": 2,
                "name": "synthesis",
                "persona": "sakthai",
                "status": "skipped",
                "output": "",
            },
            {
                "index": 3,
                "name": "ops_audit",
                "persona": "saktan",
                "status": "skipped",
                "output": "",
            },
        ],
    )
    _, _, steps_to_run = prepare_resume_context(parallel_cp, from_step="research")
    assert "research" in steps_to_run
    assert "architecture" in steps_to_run
    assert "synthesis" in steps_to_run
    assert "ops_audit" in steps_to_run


def test_engine_parallel_batch_respects_fail_fast_and_continue_on_error(monkeypatch) -> None:
    """Important #7: run_pipeline parallel wave must honor fail_fast=False / continue_on_error."""
    defn = PipelineDefinition(
        name="par-continue",
        description="Parallel continue test",
        fail_fast=True,
        steps=(
            PipelineStep(
                name="a",
                persona="saksee",
                prompt_template="{task}",
                output_key="ka",
                parallel_group="g1",
                continue_on_error=True,
            ),
            PipelineStep(
                name="b",
                persona="sakking",
                prompt_template="{task}",
                output_key="kb",
                parallel_group="g1",
            ),
            PipelineStep(
                name="c",
                persona="sakthai",
                prompt_template="{ka} {kb}",
                output_key="kc",
            ),
        ),
    )

    class _FakeResult:
        def __init__(self, text: str) -> None:
            self.text = text
            self.iterations = 1
            self.usage = {"total_tokens": 5}

    def _fake_run_persona_task(*, persona: str, **kwargs: Any) -> _FakeResult:
        if persona == "saksee":
            raise RuntimeError("transient err")
        return _FakeResult(f"ok-{persona}")

    monkeypatch.setattr("sakthai.team.engine.run_persona_task", _fake_run_persona_task)

    result = run_pipeline(defn, "Run parallel")
    executed_names = [s.step_name for s in result.steps]
    assert executed_names == ["a", "b", "c"]
    assert result.steps[0].is_error is True
    assert result.steps[2].is_error is False
    assert result.steps[2].output == "ok-sakthai"


def test_malformed_json_types_return_clean_validation_errors(tmp_path: Path) -> None:
    """Important #9: null/bool max_iterations and non-dict bodies must never raise TypeError."""
    orch = GatewayTeamOrchestrator(checkpoint_store=CheckpointStore(home=tmp_path))

    res_null = orch.validate_pipeline_spec(
        {
            "name": "bad-null",
            "steps": [
                {
                    "name": "s1",
                    "persona": "sakthai",
                    "prompt_template": "{task}",
                    "max_iterations": None,
                }
            ],
        }
    )
    assert res_null["ok"] is False
    assert res_null["valid"] is False

    res_bool = orch.save_pipeline_spec(
        {
            "name": "bad-bool",
            "steps": [
                {
                    "name": "s1",
                    "persona": "sakthai",
                    "prompt_template": "{task}",
                    "max_iterations": True,
                }
            ],
        }
    )
    assert res_bool["ok"] is False
    assert res_bool["status"] == "error"

    res_list = orch.validate_pipeline_spec(["not-a-dict"])  # type: ignore[arg-type]
    assert res_list["ok"] is False

    with pytest.raises(ValueError, match="max_iterations"):
        load_pipeline_from_dict(
            {
                "name": "bad-engine-bool",
                "steps": [
                    {
                        "name": "s1",
                        "persona": "sakthai",
                        "prompt_template": "{task}",
                        "max_iterations": False,
                    }
                ],
            }
        )

    defn_bool = PipelineDefinition(
        name="bool-iter",
        description="test",
        steps=(
            PipelineStep(
                name="s1", persona="sakthai", prompt_template="{task}", max_iterations=True
            ),
        ),
    )
    assert validate_pipeline(defn_bool).valid is False


def test_server_rejects_nested_team_paths_on_get_runs_and_delete_pipelines() -> None:
    """Important #10: /v1/team/pipelines/foo/bar and /v1/team/runs/foo/bar must return 400."""
    from sakthai.gateway.server import GatewayRequestHandler

    def _make_handler(path: str) -> tuple[GatewayRequestHandler, list[tuple[int, dict[str, Any]]]]:
        handler = object.__new__(GatewayRequestHandler)
        handler.path = path
        handler.headers = {}
        fake_server = MagicMock()
        fake_server.gateway_instance.router = MagicMock()
        handler.server = fake_server
        captured: list[tuple[int, dict[str, Any]]] = []
        handler._check_auth = lambda: True  # type: ignore[method-assign]
        handler._send_json = lambda code, body: captured.append((code, body))  # type: ignore[method-assign]
        return handler, captured

    h_del, cap_del = _make_handler("/v1/team/pipelines/foo/bar")
    h_del.do_DELETE()
    assert cap_del and cap_del[0][0] == 400
    h_del.gateway_router.handle_team_delete.assert_not_called()

    h_get, cap_get = _make_handler("/v1/team/runs/foo/bar")
    h_get.do_GET()
    assert cap_get and cap_get[0][0] == 400
    h_get.gateway_router.handle_team_run_detail.assert_not_called()


def test_registry_split_rm_guardrail_and_json_precedence_over_yaml(tmp_path: Path) -> None:
    """Minors #12 & #17: split rm flags blocked, JSON preferred over stale YAML."""
    with pytest.raises(PipelineBlockedError):
        save_custom_pipeline(
            {
                "name": "split-rm",
                "steps": [
                    {
                        "name": "s1",
                        "persona": "sakking",
                        "prompt_template": "Clean workspace with rm -r -f /tmp/x",
                        "output_key": "o",
                    }
                ],
            },
            home=tmp_path,
        )

    with pytest.raises(PipelineBlockedError):
        save_custom_pipeline(
            {
                "name": "long-rm",
                "steps": [
                    {
                        "name": "s1",
                        "persona": "sakking",
                        "prompt_template": "Run rm --recursive --force /var/data",
                        "output_key": "o",
                    }
                ],
            },
            home=tmp_path,
        )

    pipelines_dir = tmp_path / "pipelines"
    pipelines_dir.mkdir(parents=True, exist_ok=True)
    # Create stale YAML first, then save newer JSON under same slug
    (pipelines_dir / "dual-pipe.yaml").write_text(
        "name: dual-pipe\ndescription: stale yaml\nsteps:\n  - name: s1\n    persona: sakthai\n    prompt_template: '{task}'\n    output_key: out\n",
        encoding="utf-8",
    )
    save_custom_pipeline(
        {
            "name": "dual-pipe",
            "description": "fresh json",
            "steps": [
                {
                    "name": "s1",
                    "persona": "sakthai",
                    "prompt_template": "{task}",
                    "output_key": "out",
                }
            ],
        },
        home=tmp_path,
    )
    listed = {p.name: p for p in list_all_pipelines(home=tmp_path)}
    assert listed["dual-pipe"].description == "fresh json"
    assert get_pipeline_by_name("dual-pipe", home=tmp_path).description == "fresh json"


def test_cli_team_human_readable_commands_and_error_paths(tmp_path: Path, monkeypatch) -> None:
    """Exercise human-readable CLI branches for show, validate, save, delete, runs, resume."""
    monkeypatch.setenv("SAKTHAI_HOME", str(tmp_path))
    runner = CliRunner()

    # show (text + unknown)
    r_show = runner.invoke(team_cmd, ["show", "parallel-deep-dive"])
    assert r_show.exit_code == 0
    assert "parallel-deep-dive" in r_show.output

    r_show_missing = runner.invoke(team_cmd, ["show", "no-such-pipe"])
    assert r_show_missing.exit_code != 0

    # validate valid & invalid (text)
    spec_file = tmp_path / "my-pipe.json"
    spec_file.write_text(
        json.dumps(
            {
                "name": "my-pipe",
                "description": "Human CLI test",
                "steps": [
                    {
                        "name": "s1",
                        "persona": "sakthai",
                        "prompt_template": "Do {task}",
                        "output_key": "k1",
                    },
                    {
                        "name": "s2",
                        "persona": "sakking",
                        "prompt_template": "Use {k1} and {missing_var}",
                        "output_key": "k2",
                        "depends_on": ["s1"],
                    },
                ],
            }
        ),
        encoding="utf-8",
    )
    r_val = runner.invoke(team_cmd, ["validate", str(spec_file)])
    assert r_val.exit_code == 0
    assert "valid" in r_val.output.lower()

    bad_file = tmp_path / "bad.json"
    bad_file.write_text(json.dumps({"name": "BAD!", "steps": []}), encoding="utf-8")
    r_val_bad = runner.invoke(team_cmd, ["validate", str(bad_file)])
    assert r_val_bad.exit_code != 0

    # save (text + blocked + builtin)
    r_save = runner.invoke(team_cmd, ["save", str(spec_file)])
    assert r_save.exit_code == 0
    assert "Saved" in r_save.output

    blocked_file = tmp_path / "blocked.json"
    blocked_file.write_text(
        json.dumps(
            {
                "name": "blocked-pipe",
                "steps": [
                    {
                        "name": "s1",
                        "persona": "sakking",
                        "prompt_template": "rm -rf /",
                        "output_key": "o",
                    }
                ],
            }
        ),
        encoding="utf-8",
    )
    r_blocked = runner.invoke(team_cmd, ["save", str(blocked_file)])
    assert r_blocked.exit_code != 0

    # run --dry-run --stream-events, then runs (text + --id text), then resume (text)
    r_run = runner.invoke(
        team_cmd, ["run", "my-pipe", "Test dry run", "--dry-run", "--stream-events"]
    )
    assert r_run.exit_code == 0
    events = [
        json.loads(line) for line in r_run.output.splitlines() if line.strip().startswith("{")
    ]
    run_id = next(e["run_id"] for e in events if e.get("event") == "pipeline_start")

    r_runs = runner.invoke(team_cmd, ["runs"])
    assert r_runs.exit_code == 0
    assert run_id in r_runs.output

    r_run_detail = runner.invoke(team_cmd, ["runs", "--id", run_id])
    assert r_run_detail.exit_code == 0
    assert "my-pipe" in r_run_detail.output

    r_run_missing = runner.invoke(team_cmd, ["runs", "--id", "teamrun-0000000000"])
    assert r_run_missing.exit_code != 0

    r_resume = runner.invoke(team_cmd, ["resume", run_id, "--from-step", "s2", "--dry-run"])
    assert r_resume.exit_code == 0
    assert "Resumed" in r_resume.output or "completed" in r_resume.output.lower()

    # delete (text + builtin + missing)
    r_del = runner.invoke(team_cmd, ["delete", "my-pipe"])
    assert r_del.exit_code == 0
    assert "Deleted" in r_del.output

    r_del_missing = runner.invoke(team_cmd, ["delete", "my-pipe"])
    assert r_del_missing.exit_code != 0

    r_del_builtin = runner.invoke(team_cmd, ["delete", "code-review"])
    assert r_del_builtin.exit_code != 0


def test_gateway_server_team_routes_full_dispatch() -> None:
    """Exercise all new /v1/team/* routes on GatewayRequestHandler (GET/POST/DELETE)."""
    import io

    from sakthai.gateway.server import GatewayRequestHandler

    def _make_handler(
        path: str, body: dict[str, Any] | None = None
    ) -> tuple[GatewayRequestHandler, list[tuple[int, dict[str, Any]]]]:
        handler = object.__new__(GatewayRequestHandler)
        handler.path = path
        if body is not None:
            raw = json.dumps(body).encode("utf-8")
            handler.headers = {"Content-Length": str(len(raw))}
            handler.rfile = io.BytesIO(raw)
        else:
            handler.headers = {}
        fake_server = MagicMock()
        fake_server.gateway_instance.router = MagicMock()
        fake_server.gateway_instance.config.max_request_body_bytes = 1_048_576
        handler.server = fake_server
        captured: list[tuple[int, dict[str, Any]]] = []
        handler._check_auth = lambda: True  # type: ignore[method-assign]
        handler._send_json = lambda code, payload: captured.append((code, payload))  # type: ignore[method-assign]
        handler._send_error = lambda code, msg: captured.append((code, {"error": msg}))  # type: ignore[method-assign]
        return handler, captured

    # GET /v1/team/runs with non-int limit falls back to 25
    h, cap = _make_handler("/v1/team/runs?limit=notanint")
    h.gateway_router.handle_team_runs.return_value = {"ok": True, "runs": []}
    h.do_GET()
    assert cap[-1][0] == 200
    h.gateway_router.handle_team_runs.assert_called_once_with(limit=25)

    # GET /v1/team/runs/<id> -> 200, 404, 400
    for expected_code, payload in [
        (200, {"ok": True, "run": {"run_id": "teamrun-aabbccddee"}}),
        (404, {"ok": False, "status": "not_found", "error": "missing"}),
        (400, {"ok": False, "status": "error", "error": "bad"}),
    ]:
        h, cap = _make_handler("/v1/team/runs/teamrun-aabbccddee")
        h.gateway_router.handle_team_run_detail.return_value = payload
        h.do_GET()
        assert cap[-1][0] == expected_code

    # POST /v1/team/pipelines/save -> 200, 403 (blocked), 400
    for expected_code, payload in [
        (200, {"ok": True, "status": "saved"}),
        (403, {"ok": False, "status": "blocked", "error": "guardrail"}),
        (400, {"ok": False, "status": "error", "error": "invalid"}),
    ]:
        h, cap = _make_handler("/v1/team/pipelines/save", body={"name": "p1", "steps": []})
        h.gateway_router.handle_team_save.return_value = payload
        h.do_POST()
        assert cap[-1][0] == expected_code

    # POST /v1/team/pipelines/validate -> 200
    h, cap = _make_handler("/v1/team/pipelines/validate", body={"name": "p1", "steps": []})
    h.gateway_router.handle_team_validate.return_value = {"ok": True, "valid": True}
    h.do_POST()
    assert cap[-1][0] == 200

    # DELETE /v1/team/pipelines/<name> -> 200, 403, 404, 400
    for expected_code, payload in [
        (200, {"ok": True, "status": "deleted"}),
        (403, {"ok": False, "status": "forbidden"}),
        (404, {"ok": False, "status": "not_found"}),
        (400, {"ok": False, "status": "error"}),
    ]:
        h, cap = _make_handler("/v1/team/pipelines/my-custom")
        h.gateway_router.handle_team_delete.return_value = payload
        h.do_DELETE()
        assert cap[-1][0] == expected_code


def test_team_registry_edge_cases_coverage(tmp_path: Path) -> None:
    """Cover registry.py edge cases: YAML auto-detect, bad files, symlinks, string deps."""
    from sakthai.team.registry import (
        _build_definition_from_dict,
        _parse_max_iterations,
        delete_custom_pipeline,
        parse_pipeline_payload,
        serialize_pipeline,
    )

    with pytest.raises(ValueError, match="empty"):
        parse_pipeline_payload("   ")
    with pytest.raises(ValueError, match="top-level mapping"):
        parse_pipeline_payload("[1, 2, 3]", fmt="json")
    yaml_parsed = parse_pipeline_payload("name: ypipe\nsteps: []\n")
    assert yaml_parsed["name"] == "ypipe"

    assert _parse_max_iterations("12", "s1") == 12
    with pytest.raises(ValueError, match="integer"):
        _parse_max_iterations("abc", "s1")

    with pytest.raises(ValueError, match="top-level mapping"):
        _build_definition_from_dict(["bad"])  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="at least one step"):
        _build_definition_from_dict({"name": "empty", "steps": []})
    with pytest.raises(ValueError, match="must be an object"):
        _build_definition_from_dict({"name": "badstep", "steps": ["not-a-dict"]})

    built = _build_definition_from_dict(
        {
            "name": "str-dep",
            "steps": [
                {
                    "name": "s1",
                    "persona": "sakthai",
                    "prompt_template": "{task}",
                    "depends_on": "upstream",
                },
                {
                    "name": "s2",
                    "persona": "sakking",
                    "prompt_template": "{task}",
                    "depends_on": 123,
                },
            ],
        }
    )
    assert built.steps[0].depends_on == ("upstream",)
    assert built.steps[1].depends_on == ()

    # Cyclic serialize falls back to linear stages
    cyclic_def = PipelineDefinition(
        name="cyc",
        description="c",
        steps=(
            PipelineStep(name="a", persona="sakthai", prompt_template="{task}", depends_on=("b",)),
            PipelineStep(name="b", persona="sakking", prompt_template="{task}", depends_on=("a",)),
        ),
    )
    assert serialize_pipeline(cyclic_def)["stages"] == [["a"], ["b"]]

    # Custom directory edge cases: non-json file, bad slug, corrupt file, yaml-only, outside symlink
    pdir = tmp_path / "pipelines"
    pdir.mkdir(parents=True)
    (pdir / "ignore.txt").write_text("hi", encoding="utf-8")
    (pdir / "BAD_SLUG.json").write_text("{}", encoding="utf-8")
    (pdir / "corrupt-pipe.json").write_text("{not valid json", encoding="utf-8")
    (pdir / "yaml-only.yaml").write_text(
        "description: yaml only\nsteps:\n  - name: s1\n    persona: sakthai\n    prompt_template: '{task}'\n    output_key: o\n",
        encoding="utf-8",
    )
    outside = tmp_path / "outside.json"
    outside.write_text('{"name":"escaped","steps":[]}', encoding="utf-8")
    (pdir / "escaped.json").symlink_to(outside)

    names = [p.name for p in list_all_pipelines(home=tmp_path)]
    assert "yaml-only" in names
    assert "escaped" not in names
    assert get_pipeline_by_name("CODE-REVIEW", home=tmp_path).name == "code-review"
    assert get_pipeline_by_name("yaml-only", home=tmp_path).name == "yaml-only"
    assert delete_custom_pipeline("yaml-only", home=tmp_path) is True


def test_team_checkpoints_and_dag_edge_cases_coverage(tmp_path: Path, monkeypatch) -> None:
    """Cover checkpoints.py and dag.py edge branches."""
    from sakthai.team.dag import compute_execution_waves, downstream_step_names

    monkeypatch.setenv("SAKTHAI_HOME", str(tmp_path))
    store = CheckpointStore()
    assert store.runs_dir == (tmp_path / "team_runs").resolve()
    assert store.list_runs() == []

    # Invalid run_id, corrupt JSON, non-dict JSON, non-json ignored
    with pytest.raises(ValueError, match="Invalid run_id"):
        store.load("../escape")
    store.runs_dir.mkdir(parents=True, exist_ok=True)
    (store.runs_dir / "notes.txt").write_text("skip", encoding="utf-8")
    (store.runs_dir / "bad_id.json").write_text("{}", encoding="utf-8")
    (store.runs_dir / "teamrun-deadbeef01").write_text("x", encoding="utf-8")
    (store.runs_dir / "teamrun-deadbeef01.json").write_text("{bad", encoding="utf-8")
    (store.runs_dir / "teamrun-deadbeef02.json").write_text("[1,2]", encoding="utf-8")
    assert store.list_runs() == []
    with pytest.raises(ValueError, match="Corrupt"):
        store.load("teamrun-deadbeef02")

    # prepare_resume_context when all steps completed defaults to final step
    cp_done = RunCheckpoint(
        run_id="teamrun-aabbccdd01",
        pipeline_name="code-review",
        task="Done task",
        dry_run=True,
        status="completed",
        started_at="2026-12-02T10:00:00Z",
        updated_at="2026-12-02T10:01:00Z",
        context={"task": "Done task", "scope": "s-ctx", "review": "r-ctx"},
        steps=[
            {"name": "", "status": "completed"},
            {"name": "scope", "status": "completed"},
            {"name": "review", "status": "completed"},
            {"name": "verification", "status": "completed", "output": "v"},
        ],
    )
    _, ctx, to_run = prepare_resume_context(cp_done)
    assert to_run == {"verification"}
    assert ctx["scope"] == "s-ctx"
    assert ctx["review"] == "r-ctx"

    # dag.py edge branches: empty steps, duplicate names, diamond ancestors, empty prompt, bad step name
    assert compute_execution_waves([]) == []
    with pytest.raises(ValueError, match="Duplicate step name"):
        compute_execution_waves(
            [
                PipelineStep(name="dup", persona="sakthai", prompt_template="{task}"),
                PipelineStep(name="dup", persona="sakking", prompt_template="{task}"),
            ]
        )
    diamond = [
        PipelineStep(name="root", persona="sakthai", prompt_template="{task}", output_key="r"),
        PipelineStep(
            name="left",
            persona="saksee",
            prompt_template="{r}",
            output_key="l",
            parallel_group="g1",
            depends_on=("root",),
        ),
        PipelineStep(
            name="right",
            persona="sakking",
            prompt_template="{r}",
            output_key="ri",
            parallel_group="g2",
            depends_on=("root",),
        ),
        PipelineStep(
            name="join",
            persona="sakjules",
            prompt_template="{l} {ri} {}",
            output_key="j",
            depends_on=("left", "right"),
        ),
    ]
    assert downstream_step_names(diamond, "root") == {"left", "right", "join"}
    v_diamond = validate_pipeline(
        PipelineDefinition(name="diamond", description="d", steps=tuple(diamond))
    )
    assert v_diamond.valid is True

    v_empty = validate_pipeline(PipelineDefinition(name="empty", description="e", steps=()))
    assert v_empty.valid is False
    v_bad = validate_pipeline(
        PipelineDefinition(
            name="bad-steps",
            description="b",
            steps=(PipelineStep(name="bad step!", persona="sakthai", prompt_template="   "),),
        )
    )
    assert v_bad.valid is False


def test_team_cli_gateway_engine_remaining_branches(tmp_path: Path, monkeypatch) -> None:
    """Cover remaining CLI, engine dry_run, and gateway orchestrator error branches."""
    monkeypatch.setenv("SAKTHAI_HOME", str(tmp_path))
    runner = CliRunner()

    # engine.py dry_run on sequential + parallel pipeline
    res_seq = run_pipeline(get_pipeline_by_name("code-review"), "Dry seq", dry_run=True)
    assert res_seq.success is True
    assert "[DRY-RUN]" in res_seq.steps[0].output
    res_par = run_pipeline(get_pipeline_by_name("parallel-deep-dive"), "Dry par", dry_run=True)
    assert res_par.success is True
    assert len(res_par.steps) == 4

    # cli/team.py stdin validate (--json valid + invalid), save builtin error, runs --id --json, resume --json + error
    good_spec = json.dumps(
        {
            "name": "stdin-pipe",
            "steps": [
                {"name": "s1", "persona": "sakthai", "prompt_template": "{task}", "output_key": "o"}
            ],
        }
    )
    assert runner.invoke(team_cmd, ["validate", "-", "--json"], input=good_spec).exit_code == 0
    assert runner.invoke(team_cmd, ["validate", "-", "--json"], input="{bad").exit_code != 0
    assert (
        runner.invoke(
            team_cmd,
            ["validate", "-"],
            input=json.dumps(
                {
                    "name": "BAD!",
                    "steps": [{"name": "s1", "persona": "nobody", "prompt_template": "{task}"}],
                }
            ),
        ).exit_code
        != 0
    )
    builtin_override = json.dumps(
        {
            "name": "code-review",
            "steps": [
                {"name": "s1", "persona": "sakthai", "prompt_template": "{task}", "output_key": "o"}
            ],
        }
    )
    assert runner.invoke(team_cmd, ["save", "-", "--json"], input=builtin_override).exit_code != 0
    assert runner.invoke(team_cmd, ["runs", "--id", "../bad", "--json"]).exit_code != 0
    assert runner.invoke(team_cmd, ["run", "no-such-pipe", "t", "--stream-events"]).exit_code != 0
    assert runner.invoke(team_cmd, ["run", "daily-sync", "Dry test", "--dry-run"]).exit_code == 0
    assert runner.invoke(team_cmd, ["resume", "teamrun-deadbeef99", "--json"]).exit_code != 0

    # gateway.py error branches
    orch = GatewayTeamOrchestrator(checkpoint_store=CheckpointStore(home=tmp_path))
    assert orch.delete_pipeline_spec("no-such")["status"] == "not_found"
    assert orch.delete_pipeline_spec("code-review")["status"] == "forbidden"
    assert orch.get_run("../bad")["ok"] is False
    assert orch.get_run("teamrun-deadbeef99")["status"] == "not_found"
    err_evts = list(orch.stream_pipeline("", "", resume_run_id="teamrun-deadbeef99"))
    assert err_evts[0]["event"] == "pipeline_error"
    err_unknown = list(orch.stream_pipeline("no-such-pipe", "task"))
    assert err_unknown[0]["event"] == "pipeline_error"


def test_team_coverage_margin_boost(tmp_path: Path, monkeypatch) -> None:
    """Cover remaining gateway.py, checkpoints.py, and registry.py branches for >96.1% CI margin."""
    from sakthai.team.registry import delete_custom_pipeline

    monkeypatch.setenv("SAKTHAI_HOME", str(tmp_path))

    # registry.py: custom file shadowing a built-in is skipped; delete cleans .yml too
    pdir = tmp_path / "pipelines"
    pdir.mkdir(parents=True, exist_ok=True)
    (pdir / "code-review.json").write_text(
        json.dumps(
            {
                "name": "code-review",
                "steps": [{"name": "s1", "persona": "sakthai", "prompt_template": "{task}"}],
            }
        ),
        encoding="utf-8",
    )
    (pdir / "yml-pipe.yml").write_text(
        "name: yml-pipe\nsteps:\n  - name: s1\n    persona: sakthai\n    prompt_template: '{task}'\n",
        encoding="utf-8",
    )
    assert all(
        p.source == "builtin" for p in list_all_pipelines(home=tmp_path) if p.name == "code-review"
    )
    assert delete_custom_pipeline("yml-pipe", home=tmp_path) is True

    # gateway.py: cyclic custom pipeline emits pipeline_error; continue_on_error keeps running;
    # parallel wave malformed prompt format falls back cleanly without crashing.
    (pdir / "cyclic-pipe.json").write_text(
        json.dumps(
            {
                "name": "cyclic-pipe",
                "steps": [
                    {
                        "name": "a",
                        "persona": "sakthai",
                        "prompt_template": "{task}",
                        "depends_on": ["b"],
                    },
                    {
                        "name": "b",
                        "persona": "sakking",
                        "prompt_template": "{task}",
                        "depends_on": ["a"],
                    },
                ],
            }
        ),
        encoding="utf-8",
    )
    orch = GatewayTeamOrchestrator(checkpoint_store=CheckpointStore(home=tmp_path))
    cyc_evts = list(orch.stream_pipeline("cyclic-pipe", "Run cyclic", dry_run=True))
    assert cyc_evts[0]["event"] == "pipeline_error"

    (pdir / "par-badfmt.json").write_text(
        json.dumps(
            {
                "name": "par-badfmt",
                "fail_fast": False,
                "steps": [
                    {
                        "name": "p1",
                        "persona": "saksee",
                        "prompt_template": "Broken {missing_key}",
                        "output_key": "k1",
                        "parallel_group": "g1",
                        "continue_on_error": True,
                    },
                    {
                        "name": "p2",
                        "persona": "sakking",
                        "prompt_template": "Ok {task}",
                        "output_key": "k2",
                        "parallel_group": "g1",
                    },
                    {
                        "name": "seq_err",
                        "persona": "sakthai",
                        "prompt_template": "Seq {task}",
                        "output_key": "k3",
                        "continue_on_error": True,
                    },
                ],
            }
        ),
        encoding="utf-8",
    )
    router = MagicMock()

    def _flaky_chat(payload: dict[str, Any]):
        if payload["model"] in ("saksee", "sakthai"):
            raise RuntimeError("step boom")
        return {"choices": [{"message": {"content": "good"}}]}, False

    router.handle_chat_completion.side_effect = _flaky_chat
    orch_flaky = GatewayTeamOrchestrator(
        router=router, checkpoint_store=CheckpointStore(home=tmp_path)
    )
    flaky_evts = list(orch_flaky.stream_pipeline("par-badfmt", "Flaky test", stream_steps=False))
    assert any(e["event"] == "step_failed" and e["step_name"] == "p1" for e in flaky_evts)
    assert any(e["event"] == "step_failed" and e["step_name"] == "seq_err" for e in flaky_evts)
    assert flaky_evts[-1]["event"] == "pipeline_complete"
