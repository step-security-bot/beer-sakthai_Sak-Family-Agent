from __future__ import annotations

import json
import os
import re
import subprocess
from pathlib import Path
from typing import Annotated, Literal

from mcp.server.fastmcp import FastMCP
from pydantic import BaseModel, Field

WORKSPACE_ROOT = Path(os.environ.get("WORKSPACE_ROOT", "/workspace")).resolve()
KEYWORD_RE = re.compile(r"^[A-Za-z0-9_ .\[\]()\-]*$")
MAX_OUTPUT_CHARS = 6000
mcp = FastMCP("test-runner")


class TestDiscoveryResult(BaseModel):
    status: Literal["OK", "EMPTY", "ERROR"]
    test_count: int = 0
    tests: list[str] = Field(default_factory=list)
    error: str | None = None


class PytestResult(BaseModel):
    status: Literal["PASSED", "FAILED", "NO_TESTS", "TIMEOUT", "ERROR"]
    exit_code: int
    summary: str
    output_tail: str = ""
    error: str | None = None


class LintIssue(BaseModel):
    file: str
    line: int
    column: int
    code: str
    message: str


class LintResult(BaseModel):
    status: Literal["CLEAN", "ISSUES", "ERROR"]
    issue_count: int = 0
    issues: list[LintIssue] = Field(default_factory=list)
    error: str | None = None


def safe_target(spec: str) -> tuple[Path, str]:
    path_part, separator, node_part = spec.partition("::")
    candidate = (WORKSPACE_ROOT / (path_part or ".")).resolve()
    try:
        relative = candidate.relative_to(WORKSPACE_ROOT)
    except ValueError as exc:
        raise ValueError(f"Target '{spec}' escapes workspace root.") from exc
    if candidate.is_symlink():
        raise ValueError("Symlink targets are not allowed.")
    node_suffix = f"::{node_part}" if separator else ""
    if node_suffix and not re.fullmatch(r"::[A-Za-z0-9_./:-]+", node_suffix):
        raise ValueError("Invalid pytest node ID.")
    return candidate, f"{relative}{node_suffix}"


def run_process(args: list[str], timeout: int) -> subprocess.CompletedProcess[str] | subprocess.TimeoutExpired:
    try:
        return subprocess.run(args, cwd=WORKSPACE_ROOT, capture_output=True, text=True,
            timeout=timeout, check=False, shell=False)
    except subprocess.TimeoutExpired as exc:
        return exc
    except OSError as exc:
        raise RuntimeError(f"Could not start {args[0]}: {exc}") from exc


@mcp.tool()
def discover_tests(
    target_path: Annotated[str, Field(description="Relative directory or test file to collect pytest node IDs from.")] = ".",
) -> dict:
    """Collect pytest node IDs without executing tests."""
    try:
        target, relative = safe_target(target_path)
    except ValueError as exc:
        return TestDiscoveryResult(status="ERROR", error=str(exc)).model_dump()
    if not target.exists():
        return TestDiscoveryResult(status="ERROR", error=f"Target path does not exist: {target_path}").model_dump()
    try:
        proc = run_process(["pytest", "--collect-only", "-q", "-o", "cache_dir=/tmp/pytest_cache", relative], 30)
    except RuntimeError as exc:
        return TestDiscoveryResult(status="ERROR", error=str(exc)).model_dump()
    if isinstance(proc, subprocess.TimeoutExpired):
        return TestDiscoveryResult(status="ERROR", error="Test discovery timed out after 30 seconds.").model_dump()
    if proc.returncode == 5:
        return TestDiscoveryResult(status="EMPTY").model_dump()
    if proc.returncode != 0:
        output = (proc.stdout + "\n" + proc.stderr).strip()[-1000:]
        return TestDiscoveryResult(status="ERROR", error=output).model_dump()
    nodes = [line.strip() for line in proc.stdout.splitlines() if "::" in line and not line.startswith("=")]
    return TestDiscoveryResult(status="OK" if nodes else "EMPTY", test_count=len(nodes), tests=nodes[:200]).model_dump()


@mcp.tool()
def run_pytest(
    target_path: Annotated[str, Field(description="Relative test directory, file, or pytest node ID.")] = ".",
    keyword_expr: Annotated[str, Field(description="Optional pytest -k expression; restricted to safe characters.")] = "",
    max_fail: Annotated[int, Field(ge=1, le=50)] = 5,
    timeout_seconds: Annotated[int, Field(ge=5, le=300)] = 120,
) -> dict:
    """Run pytest with a bounded timeout, failure count, and output size."""
    try:
        target, relative = safe_target(target_path)
    except ValueError as exc:
        return PytestResult(status="ERROR", exit_code=-1, summary="Invalid target", error=str(exc)).model_dump()
    if not target.exists():
        return PytestResult(status="ERROR", exit_code=-1, summary="Missing target", error=f"Target does not exist: {target_path}").model_dump()
    if keyword_expr and not KEYWORD_RE.fullmatch(keyword_expr):
        return PytestResult(status="ERROR", exit_code=-1, summary="Invalid keyword expression", error="keyword_expr contains disallowed characters.").model_dump()
    args = ["pytest", "--tb=short", "-q", f"--maxfail={max_fail}", "-o", "cache_dir=/tmp/pytest_cache"]
    if keyword_expr:
        args.extend(["-k", keyword_expr])
    args.append(relative)
    try:
        proc = run_process(args, timeout_seconds)
    except RuntimeError as exc:
        return PytestResult(status="ERROR", exit_code=-1, summary="Could not start pytest", error=str(exc)).model_dump()
    if isinstance(proc, subprocess.TimeoutExpired):
        out = proc.stdout or ""
        err = proc.stderr or ""
        if isinstance(out, bytes):
            out = out.decode(errors="replace")
        if isinstance(err, bytes):
            err = err.decode(errors="replace")
        partial = (out + "\n" + err)[-MAX_OUTPUT_CHARS:]
        return PytestResult(status="TIMEOUT", exit_code=124,
            summary=f"Timed out after {timeout_seconds} seconds", output_tail=partial,
            error="Pytest exceeded timeout_seconds.").model_dump()
    combined = (proc.stdout + ("\n" + proc.stderr if proc.stderr else "")).strip()
    lines = [line for line in combined.splitlines() if line.strip()]
    summary = lines[-1] if lines else f"Exited with code {proc.returncode}"
    status: Literal["PASSED", "FAILED", "NO_TESTS", "TIMEOUT", "ERROR"]
    status = "PASSED" if proc.returncode == 0 else "FAILED" if proc.returncode == 1 else "NO_TESTS" if proc.returncode == 5 else "ERROR"
    return PytestResult(status=status, exit_code=proc.returncode, summary=summary,
        output_tail=combined[-MAX_OUTPUT_CHARS:]).model_dump()


@mcp.tool()
def run_ruff_check(
    target_path: Annotated[str, Field(description="Relative Python file or directory to lint.")] = ".",
) -> dict:
    """Run Ruff without cache or file modifications and return structured issues."""
    try:
        target, relative = safe_target(target_path)
    except ValueError as exc:
        return LintResult(status="ERROR", error=str(exc)).model_dump()
    if not target.exists():
        return LintResult(status="ERROR", error=f"Target path does not exist: {target_path}").model_dump()
    try:
        proc = run_process(["ruff", "check", "--output-format=json", "--no-cache", relative], 30)
    except RuntimeError as exc:
        return LintResult(status="ERROR", error=str(exc)).model_dump()
    if isinstance(proc, subprocess.TimeoutExpired):
        return LintResult(status="ERROR", error="Ruff check timed out after 30 seconds.").model_dump()
    if proc.returncode not in (0, 1):
        return LintResult(status="ERROR", error=f"Ruff exited {proc.returncode}: {proc.stderr[-500:]}").model_dump()
    try:
        raw_items = json.loads(proc.stdout or "[]")
    except json.JSONDecodeError as exc:
        return LintResult(status="ERROR", error=f"Invalid Ruff JSON: {exc}").model_dump()
    issues: list[LintIssue] = []
    for item in raw_items[:100]:
        file_path = Path(item.get("filename", "")).resolve()
        try:
            relative_file = str(file_path.relative_to(WORKSPACE_ROOT))
        except ValueError:
            relative_file = str(file_path)
        location = item.get("location", {})
        issues.append(LintIssue(file=relative_file, line=int(location.get("row", 0)),
            column=int(location.get("column", 0)), code=str(item.get("code", "RUFF")),
            message=str(item.get("message", ""))))
    return LintResult(status="ISSUES" if issues else "CLEAN", issue_count=len(issues), issues=issues).model_dump()


if __name__ == "__main__":
    mcp.run(transport="stdio")
