"""CLI commands for multi-agent team workflows and declarative pipelines."""

from __future__ import annotations

import asyncio
import json
import sys

import click
from rich.console import Console
from rich.table import Table

from ..team import (
    PipelineStep,
    StepResult,
    get_pipeline,
)
from ..team import (
    run_pipeline as execute_pipeline,
)

console = Console()


@click.group(name="team")
def team_cmd() -> None:
    """Multi-agent team orchestration and declarative pipelines."""


@team_cmd.command(name="list")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON.")
def list_cmd(as_json: bool) -> None:
    """List available multi-agent team pipelines (built-in and custom)."""
    from ..team.registry import list_all_pipelines, serialize_pipeline

    pipelines = list_all_pipelines()

    if as_json:
        payload = [
            {
                **serialize_pipeline(p),
                "step_count": len(p.steps),
                "personas": [s.persona for s in p.steps],
            }
            for p in pipelines
        ]
        click.echo(json.dumps(payload, indent=2))
        return

    table = Table(title="Sak Family Team Pipelines", show_header=True, header_style="bold cyan")
    table.add_column("Pipeline", style="bold green")
    table.add_column("Source", style="magenta")
    table.add_column("Description", style="white")
    table.add_column("Stages / Personas", style="cyan")

    for p in pipelines:
        flow = " ➔ ".join(f"[{s.persona.upper()}]" for s in p.steps)
        badge = "[custom]" if p.source == "custom" else "builtin"
        table.add_row(p.name, badge, p.description, flow)

    console.print(table)


@team_cmd.command(name="show")
@click.argument("name")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON.")
def show_cmd(name: str, as_json: bool) -> None:
    """Show details of a team workflow pipeline."""
    from ..team.registry import serialize_pipeline

    try:
        pipeline = get_pipeline(name)
    except Exception as exc:
        click.echo(f"Error: {exc}", err=True)
        sys.exit(1)

    if as_json:
        click.echo(json.dumps(serialize_pipeline(pipeline), indent=2))
        return

    console.print(
        f"\n[bold cyan]Pipeline:[/bold cyan] [bold green]{pipeline.name}[/bold green] (v{pipeline.version})"
    )
    console.print(f"[bold]Description:[/bold] {pipeline.description}\n")

    table = Table(
        title=f"Steps ({len(pipeline.steps)})", show_header=True, header_style="bold cyan"
    )
    table.add_column("#", style="dim")
    table.add_column("Step Name", style="bold")
    table.add_column("Persona", style="cyan")
    table.add_column("Output Key", style="yellow")
    table.add_column("Max Iter", style="magenta")

    for idx, s in enumerate(pipeline.steps, 1):
        table.add_row(
            str(idx), s.name, s.persona.upper(), s.output_key or "-", str(s.max_iterations)
        )

    console.print(table)
    console.print()


@team_cmd.command(name="validate")
@click.argument("name_or_path")
@click.option("--json", "as_json", is_flag=True, help="Output validation result as JSON.")
def validate_cmd(name_or_path: str, as_json: bool) -> None:
    """Validate a pipeline DAG (cycles, personas, and template placeholders)."""
    from ..team.dag import validate_pipeline
    from ..team.engine import load_pipeline_from_dict
    from ..team.registry import parse_pipeline_payload

    try:
        if name_or_path == "-":
            raw = sys.stdin.read()
            pipeline = load_pipeline_from_dict(parse_pipeline_payload(raw))
        else:
            pipeline = get_pipeline(name_or_path)
    except Exception as exc:  # noqa: BLE001
        if as_json:
            click.echo(
                json.dumps({"ok": False, "valid": False, "errors": [str(exc)], "warnings": []})
            )
        else:
            click.echo(f"Error: {exc}", err=True)
        sys.exit(1)

    result = validate_pipeline(pipeline)
    if as_json:
        click.echo(json.dumps({"ok": result.valid, **result.to_dict()}, indent=2))
    else:
        if result.valid:
            console.print(f"[green]✓ Pipeline '{pipeline.name}' is valid.[/green]")
            console.print(f"Waves: {result.stages}")
        else:
            console.print(f"[red]✗ Pipeline '{pipeline.name}' has errors:[/red]")
            for err in result.errors:
                console.print(f"  - {err}")
        for warn in result.warnings:
            console.print(f"[yellow]! Warning: {warn}[/yellow]")

    if not result.valid:
        sys.exit(1)


@team_cmd.command(name="save")
@click.argument("source")
@click.option("--json", "as_json", is_flag=True, help="Output result as JSON.")
def save_cmd(source: str, as_json: bool) -> None:
    """Validate and persist a custom pipeline from a JSON/YAML file or '-' (stdin)."""
    from pathlib import Path

    from ..team.registry import (
        PipelineBlockedError,
        parse_pipeline_payload,
        save_custom_pipeline,
        serialize_pipeline,
    )

    try:
        if source == "-":
            raw = sys.stdin.read()
            fmt = None
        else:
            p = Path(source).expanduser().resolve()
            raw = p.read_text(encoding="utf-8")
            fmt = "yaml" if p.suffix.lower() in (".yaml", ".yml") else "json"
        data = parse_pipeline_payload(raw, fmt=fmt)
        saved = save_custom_pipeline(data)
    except PipelineBlockedError as exc:
        payload = {"ok": False, "status": "blocked", "error": str(exc), "reason": exc.reason}
        click.echo(json.dumps(payload) if as_json else f"Blocked: {exc}", err=not as_json)
        sys.exit(2)
    except Exception as exc:  # noqa: BLE001
        msg = str(exc)
        status = "forbidden" if "Cannot modify built-in pipeline" in msg else "error"
        payload = {"ok": False, "status": status, "error": msg}
        click.echo(json.dumps(payload) if as_json else f"Error: {msg}", err=not as_json)
        sys.exit(1)

    if as_json:
        click.echo(
            json.dumps({"ok": True, "status": "saved", "pipeline": serialize_pipeline(saved)})
        )
    else:
        console.print(f"[green]✓ Saved custom pipeline '{saved.name}'.[/green]")


@team_cmd.command(name="delete")
@click.argument("name")
@click.option("--json", "as_json", is_flag=True, help="Output result as JSON.")
def delete_cmd(name: str, as_json: bool) -> None:
    """Delete a custom pipeline (built-in pipelines cannot be deleted)."""
    from ..team.registry import delete_custom_pipeline

    try:
        deleted = delete_custom_pipeline(name)
    except ValueError as exc:
        msg = str(exc)
        status = "forbidden" if "Cannot modify built-in pipeline" in msg else "error"
        payload = {"ok": False, "status": status, "error": msg}
        click.echo(json.dumps(payload) if as_json else f"Error: {msg}", err=not as_json)
        sys.exit(1)

    if not deleted:
        payload = {
            "ok": False,
            "status": "not_found",
            "error": f"Custom pipeline '{name}' not found.",
        }
        click.echo(json.dumps(payload) if as_json else payload["error"], err=not as_json)
        sys.exit(1)

    if as_json:
        click.echo(json.dumps({"ok": True, "status": "deleted", "name": name}))
    else:
        console.print(f"[green]✓ Deleted custom pipeline '{name}'.[/green]")


@team_cmd.command(name="runs")
@click.option("--id", "run_id", default=None, help="Inspect a single run checkpoint by ID.")
@click.option("--limit", default=25, show_default=True, type=int, help="Maximum runs to return.")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON.")
def runs_cmd(run_id: str | None, limit: int, as_json: bool) -> None:
    """List or inspect persisted team pipeline run checkpoints."""
    from ..team.checkpoints import CheckpointStore

    store = CheckpointStore()
    if run_id:
        try:
            cp = store.load(run_id)
        except FileNotFoundError as exc:
            payload = {"ok": False, "status": "not_found", "error": str(exc)}
            click.echo(json.dumps(payload) if as_json else str(exc), err=not as_json)
            sys.exit(1)
        except ValueError as exc:
            payload = {"ok": False, "status": "error", "error": str(exc)}
            click.echo(json.dumps(payload) if as_json else str(exc), err=not as_json)
            sys.exit(1)

        if as_json:
            click.echo(json.dumps({"ok": True, "run": cp.to_dict()}, indent=2))
        else:
            console.print(f"[bold cyan]{cp.run_id}[/bold cyan] ({cp.pipeline_name}) — {cp.status}")
        return

    runs = store.list_runs(limit=limit)
    if as_json:
        click.echo(json.dumps({"ok": True, "count": len(runs), "runs": runs}, indent=2))
        return

    table = Table(title=f"Team Run History ({len(runs)})", show_header=True)
    table.add_column("Run ID", style="cyan")
    table.add_column("Pipeline", style="green")
    table.add_column("Status", style="yellow")
    table.add_column("Dry-Run", style="magenta")
    table.add_column("Duration (ms)", style="dim")
    for r in runs:
        table.add_row(
            r["run_id"],
            r["pipeline_name"],
            r["status"],
            "yes" if r["dry_run"] else "no",
            f"{r['total_duration_ms']:.1f}",
        )
    console.print(table)


@team_cmd.command(name="run")
@click.argument("pipeline_name")
@click.argument("task")
@click.option("-v", "--verbose", is_flag=True, help="Enable verbose log output.")
@click.option("--dry-run", is_flag=True, help="Simulate DAG execution with $0.00 LLM spend.")
@click.option(
    "--stream-events",
    is_flag=True,
    help="Emit structured NDJSON lifecycle/token events (for dashboard SSE fallback).",
)
@click.option("--json", "as_json", is_flag=True, help="Output consolidated result as JSON.")
def run_cmd(
    pipeline_name: str,
    task: str,
    verbose: bool,
    dry_run: bool,
    stream_events: bool,
    as_json: bool,
) -> None:
    """Execute a team workflow pipeline on a task."""
    if stream_events:
        from ..team.gateway import GatewayTeamOrchestrator

        orch = GatewayTeamOrchestrator()
        had_error = False
        for evt in orch.stream_pipeline(pipeline_name, task, dry_run=dry_run):
            click.echo(json.dumps(evt, ensure_ascii=False))
            sys.stdout.flush()
            if evt.get("event") == "pipeline_error" or (
                evt.get("event") == "pipeline_complete" and not evt.get("ok", True)
            ):
                had_error = True
        if had_error:
            sys.exit(1)
        return

    try:
        pipeline = get_pipeline(pipeline_name)
    except Exception as exc:
        click.echo(f"Error: {exc}", err=True)
        sys.exit(1)

    if not as_json:
        console.print(
            f"\n[bold cyan]🚀 Launching Team Workflow:[/bold cyan] [bold green]{pipeline.name}[/bold green]"
        )
        console.print(f"[bold]Task:[/bold] {task}\n")

    def on_step_start(step: PipelineStep, idx: int, total: int) -> None:
        if not as_json:
            console.print(
                f"[cyan]▶ [{idx}/{total}][/cyan] Running step [bold]{step.name}[/bold] with persona [bold yellow]{step.persona.upper()}[/bold yellow]..."
            )

    def on_step_complete(step_res: StepResult, idx: int, total: int) -> None:
        if not as_json:
            if step_res.is_error:
                console.print(
                    f"  [red]✗ Failed ({step_res.duration_seconds:.2f}s): {step_res.error_message}[/red]"
                )
            else:
                tokens = step_res.usage.get("total_tokens", 0)
                console.print(
                    f"  [green]✓ Done[/green] in {step_res.duration_seconds:.2f}s ({step_res.iterations} iters, {tokens:,} tokens)"
                )

    exec_kwargs: dict[str, object] = {}
    if dry_run:
        exec_kwargs["dry_run"] = True

    result = execute_pipeline(
        pipeline,
        task,
        on_step_start=on_step_start,
        on_step_complete=on_step_complete,
        verbose=verbose,
        **exec_kwargs,  # type: ignore[arg-type]
    )

    if as_json:
        payload = {
            "pipeline": result.pipeline_name,
            "task": result.task,
            "success": result.success,
            "total_duration_seconds": result.total_duration_seconds,
            "total_tokens": result.total_tokens,
            "steps": [
                {
                    "name": s.step_name,
                    "persona": s.persona,
                    "output": s.output,
                    "iterations": s.iterations,
                    "tokens": s.usage.get("total_tokens", 0),
                    "duration_s": s.duration_seconds,
                    "is_error": s.is_error,
                    "error": s.error_message,
                }
                for s in result.steps
            ],
            "context": result.context,
        }
        click.echo(json.dumps(payload, indent=2))
    else:
        console.print("\n" + "=" * 60)
        console.print(result.summary)
        console.print("=" * 60 + "\n")

    if not result.success:
        sys.exit(1)


@team_cmd.command(name="resume")
@click.argument("run_id")
@click.option("--from-step", default=None, help="Explicit step name to re-run from.")
@click.option("--dry-run", is_flag=True, help="Simulate resumed execution with $0.00 spend.")
@click.option(
    "--stream-events",
    is_flag=True,
    help="Emit structured NDJSON lifecycle/token events.",
)
@click.option("--json", "as_json", is_flag=True, help="Output consolidated final event as JSON.")
def resume_cmd(
    run_id: str,
    from_step: str | None,
    dry_run: bool,
    stream_events: bool,
    as_json: bool,
) -> None:
    """Resume a persisted team run checkpoint reusing cached upstream outputs."""
    from ..team.gateway import GatewayTeamOrchestrator

    orch = GatewayTeamOrchestrator()
    final_evt: dict[str, object] | None = None
    had_error = False

    for evt in orch.stream_pipeline(
        "",
        "",
        dry_run=dry_run,
        resume_run_id=run_id,
        from_step=from_step,
    ):
        if stream_events:
            click.echo(json.dumps(evt, ensure_ascii=False))
            sys.stdout.flush()
        if evt.get("event") in ("pipeline_complete", "pipeline_error"):
            final_evt = evt
            if evt.get("event") == "pipeline_error" or not evt.get("ok", True):
                had_error = True

    if not stream_events:
        if as_json:
            click.echo(json.dumps(final_evt or {"ok": False, "error": "No events"}, indent=2))
        elif final_evt:
            status = final_evt.get("status", "unknown")
            console.print(
                f"[bold]Resume finished ({status})[/bold] — Run ID: {final_evt.get('run_id')}"
            )
    if had_error:
        sys.exit(1)


@team_cmd.group(name="gh")
def gh_cmd() -> None:
    """GitHub CLI dynamic subagents and workflow automation."""


@gh_cmd.command(name="maintenance")
@click.option(
    "--vacuum", is_flag=True, default=False, help="Vacuum and check SQLite memory stores."
)
@click.option(
    "--audit", is_flag=True, default=False, help="Run fleet audit alongside backlog sync."
)
@click.option("--json", "as_json", is_flag=True, default=False, help="Emit output as JSON.")
def gh_maintenance_cmd(vacuum: bool, audit: bool, as_json: bool) -> None:
    """Run weekly maintenance and backlog sync pipeline via GitHub subagent."""
    from ..team.github_subagents import run_github_maintenance_pipeline

    report = asyncio.run(run_github_maintenance_pipeline(vacuum=vacuum, run_audit=audit))
    if as_json:
        payload = {
            "workflow_id": report.workflow_id,
            "phases_completed": report.phases_completed,
            "open_prs_audited": report.open_prs_audited,
            "details": report.details,
            "auto_merge_blocked": report.auto_merge_blocked,
        }
        click.echo(json.dumps(payload, indent=2))
        return

    console.print(
        f"\n[bold green]✓ Weekly Maintenance Pipeline Completed:[/bold green] {report.workflow_id}"
    )
    console.print(f"[bold]Phases:[/bold] {' ➔ '.join(report.phases_completed)}")
    console.print(f"[bold]Open PRs Audited:[/bold] {report.open_prs_audited}")
    console.print(f"[bold]Auto-Merge Blocked:[/bold] {report.auto_merge_blocked}\n")


@gh_cmd.command(name="audit")
@click.option("--json", "as_json", is_flag=True, default=False, help="Emit output as JSON.")
def gh_audit_cmd(as_json: bool) -> None:
    """Run pull request and workflow audit pipeline via GitHub subagent."""
    from ..team.github_subagents import run_github_audit_pipeline

    report = asyncio.run(run_github_audit_pipeline())
    if as_json:
        payload = {
            "workflow_id": report.workflow_id,
            "phases_completed": report.phases_completed,
            "open_prs_audited": report.open_prs_audited,
            "high_risk_detected": report.high_risk_detected,
            "boost_triggered": report.boost_triggered,
            "details": report.details,
        }
        click.echo(json.dumps(payload, indent=2))
        return

    console.print(
        f"\n[bold green]✓ GitHub Audit Pipeline Completed:[/bold green] {report.workflow_id}"
    )
    console.print(f"[bold]Phases:[/bold] {' ➔ '.join(report.phases_completed)}")
    console.print(f"[bold]Open PRs Audited:[/bold] {report.open_prs_audited}")
    console.print(f"[bold]High Risk Detected:[/bold] {report.high_risk_detected}")
    console.print(f"[bold]Deep Reasoning Boost:[/bold] {report.boost_triggered}\n")


@gh_cmd.command(name="security")
@click.option("--json", "as_json", is_flag=True, default=False, help="Emit output as JSON.")
def gh_security_cmd(as_json: bool) -> None:
    """Run repository security and governance audit via GitHub subagent."""
    from ..team.github_subagents import run_github_security_pipeline

    report = asyncio.run(run_github_security_pipeline())
    if as_json:
        payload = {
            "workflow_id": report.workflow_id,
            "phases_completed": report.phases_completed,
            "details": report.details,
            "auto_merge_blocked": report.auto_merge_blocked,
        }
        click.echo(json.dumps(payload, indent=2))
        return

    console.print(
        f"\n[bold green]✓ Repository Security Audit Completed:[/bold green] {report.workflow_id}"
    )
    console.print(f"[bold]Phases:[/bold] {' ➔ '.join(report.phases_completed)}")
    for d in report.details:
        phase = d.get("phase")
        if phase == "branch_protection":
            console.print(
                f"  • Branch Protection: {'Enabled' if d.get('protected') else 'Disabled / Unconfigured'}"
            )
        elif phase == "action_pinning":
            console.print(f"  • Unpinned Action References: {d.get('unpinned_count', 0)}")
        elif phase == "credential_hygiene":
            console.print(f"  • Credential Hygiene: {d.get('status', 'unknown').upper()}")
    console.print(f"[bold]Auto-Merge Blocked:[/bold] {report.auto_merge_blocked}\n")
