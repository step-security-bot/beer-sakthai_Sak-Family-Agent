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
MAX_FILE_BYTES = 1_048_576
SKIP_DIRS = {".git", ".venv", "venv", "node_modules", "__pycache__", ".pytest_cache", ".ruff_cache", "dist", "build"}
SECRET_RULES: list[tuple[str, Literal["HIGH", "MEDIUM"], re.Pattern[str]]] = [
    ("SEC-AWS-KEY", "HIGH", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("SEC-GITHUB-TOKEN", "HIGH", re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{36}\b")),
    ("SEC-PRIVATE-KEY", "HIGH", re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----")),
    ("SEC-OPENAI-KEY", "HIGH", re.compile(r"\bsk-(?:proj-)?[A-Za-z0-9_-]{20,}\b")),
    ("SEC-GOOGLE-API-KEY", "HIGH", re.compile(r"\bAIza[0-9A-Za-z_-]{35}\b")),
    (
        "SEC-GENERIC-ASSIGNMENT",
        "MEDIUM",
        re.compile(r"(?i)\b(?:api_key|apikey|secret_key|access_token|auth_token|password|passwd)\b\s*[:=]\s*['\"]([^'\"\s]{8,})['\"]"),
    ),
]
SENSITIVE_KEY_RE = re.compile(r"(?i)(password|secret|token|api_key|private_key|credential)")
mcp = FastMCP("security-auditor")


class Finding(BaseModel):
    rule_id: str
    severity: Literal["HIGH", "MEDIUM", "LOW"]
    file: str
    line: int
    message: str
    snippet: str = ""


class AuditReport(BaseModel):
    status: Literal["CLEAN", "FINDINGS", "ERROR"]
    files_scanned: int = 0
    finding_count: int = 0
    findings: list[Finding] = Field(default_factory=list)
    error: str | None = None


def safe_resolve(relative_path: str) -> Path:
    candidate = (WORKSPACE_ROOT / relative_path).resolve()
    try:
        candidate.relative_to(WORKSPACE_ROOT)
    except ValueError as exc:
        raise ValueError(f"Path '{relative_path}' escapes workspace root.") from exc
    return candidate


def redact(value: str) -> str:
    if len(value) <= 8:
        return "***REDACTED***"
    return f"{value[:4]}...{value[-2:]}"


def iter_text_files(root: Path, max_files: int) -> list[Path]:
    if root.is_file():
        return [root] if not root.is_symlink() and root.stat().st_size <= MAX_FILE_BYTES else []
    collected: list[Path] = []
    for current_dir, dirnames, filenames in os.walk(root, followlinks=False):
        dirnames[:] = sorted(
            name for name in dirnames
            if name not in SKIP_DIRS and not (Path(current_dir) / name).is_symlink()
        )
        for filename in sorted(filenames):
            path = Path(current_dir) / filename
            try:
                if path.is_symlink() or path.stat().st_size > MAX_FILE_BYTES:
                    continue
            except OSError:
                continue
            collected.append(path)
            if len(collected) >= max_files:
                return collected
    return collected


@mcp.tool()
def scan_secrets(
    target_path: Annotated[str, Field(description="Relative repository path to scan.")] = ".",
    max_files: Annotated[int, Field(ge=1, le=2000, description="Maximum files to inspect.")] = 500,
) -> dict:
    """Scan repository text files for common credentials and redact matched values."""
    try:
        target = safe_resolve(target_path)
    except ValueError as exc:
        return AuditReport(status="ERROR", error=str(exc)).model_dump()
    if not target.exists():
        return AuditReport(status="ERROR", error=f"Target path does not exist: {target_path}").model_dump()

    findings: list[Finding] = []
    scanned = 0
    for path in iter_text_files(target, max_files):
        try:
            raw = path.read_bytes()
        except OSError:
            continue
        if b"\x00" in raw[:4096]:
            continue
        scanned += 1
        text = raw.decode("utf-8", errors="ignore")
        relative = str(path.relative_to(WORKSPACE_ROOT))
        for line_no, line in enumerate(text.splitlines(), start=1):
            for rule_id, severity, pattern in SECRET_RULES:
                match = pattern.search(line)
                if not match:
                    continue
                value = match.group(1) if match.lastindex else match.group(0)
                findings.append(Finding(
                    rule_id=rule_id,
                    severity=severity,
                    file=relative,
                    line=line_no,
                    message="Potential hardcoded credential detected; value redacted.",
                    snippet=redact(value),
                ))
                if len(findings) >= 100:
                    break
            if len(findings) >= 100:
                break
        if len(findings) >= 100:
            break
    return AuditReport(
        status="FINDINGS" if findings else "CLEAN",
        files_scanned=scanned,
        finding_count=len(findings),
        findings=findings,
    ).model_dump()


@mcp.tool()
def audit_dockerfile(
    dockerfile_path: Annotated[str, Field(description="Relative path to a Dockerfile.")] = "Dockerfile",
) -> dict:
    """Check a Dockerfile for basic image pinning, user, healthcheck, and build-secret risks."""
    try:
        path = safe_resolve(dockerfile_path)
    except ValueError as exc:
        return AuditReport(status="ERROR", error=str(exc)).model_dump()
    if not path.is_file():
        return AuditReport(status="ERROR", error=f"Dockerfile not found: {dockerfile_path}").model_dump()

    relative = str(path.relative_to(WORKSPACE_ROOT))
    findings: list[Finding] = []
    non_root_user = False
    has_healthcheck = False
    try:
        lines = path.read_text(encoding="utf-8", errors="ignore").splitlines()
    except OSError as exc:
        return AuditReport(status="ERROR", error=f"Cannot read Dockerfile: {exc}").model_dump()

    for line_no, line in enumerate(lines, start=1):
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        upper = stripped.upper()
        if upper.startswith("FROM "):
            image_ref = stripped.split()[1]
            if image_ref.lower() != "scratch" and (":" not in image_ref or image_ref.endswith(":latest")):
                findings.append(Finding(rule_id="DOCKER-UNPINNED-BASE", severity="MEDIUM", file=relative, line=line_no,
                    message="Pin the base image to an explicit tag or digest.", snippet=stripped[:120]))
        if upper.startswith("USER "):
            user = stripped.split(maxsplit=1)[1].strip().lower()
            non_root_user = user not in {"root", "0", "0:0"}
        if upper.startswith("HEALTHCHECK "):
            has_healthcheck = True
        if upper.startswith("ADD ") and ("http://" in stripped or "https://" in stripped):
            findings.append(Finding(rule_id="DOCKER-REMOTE-ADD", severity="MEDIUM", file=relative, line=line_no,
                message="Avoid remote ADD; verify downloads explicitly.", snippet=stripped[:120]))
        if upper.startswith(("ENV ", "ARG ")) and SENSITIVE_KEY_RE.search(stripped):
            findings.append(Finding(rule_id="DOCKER-BUILD-SECRET", severity="HIGH", file=relative, line=line_no,
                message="Avoid putting secrets in ENV or ARG; use build secrets or runtime injection.", snippet=stripped[:120]))
        if upper.startswith("RUN ") and re.search(r"(?:curl|wget).*\|\s*(?:sh|bash)", stripped):
            findings.append(Finding(rule_id="DOCKER-PIPE-TO-SHELL", severity="HIGH", file=relative, line=line_no,
                message="Avoid piping unverified remote scripts into a shell.", snippet=stripped[:120]))

    if not non_root_user:
        findings.append(Finding(rule_id="DOCKER-ROOT-USER", severity="HIGH", file=relative, line=1,
            message="No non-root USER instruction found."))
    if not has_healthcheck:
        findings.append(Finding(rule_id="DOCKER-NO-HEALTHCHECK", severity="LOW", file=relative, line=1,
            message="No HEALTHCHECK instruction found; add one for long-running services where useful."))
    return AuditReport(status="FINDINGS" if findings else "CLEAN", files_scanned=1,
        finding_count=len(findings), findings=findings).model_dump()


@mcp.tool()
def scan_python_sast(
    target_path: Annotated[str, Field(description="Relative directory or Python file to scan with Bandit.")] = ".",
) -> dict:
    """Run Bandit without a shell and return structured, bounded findings."""
    try:
        target = safe_resolve(target_path)
    except ValueError as exc:
        return AuditReport(status="ERROR", error=str(exc)).model_dump()
    if not target.exists():
        return AuditReport(status="ERROR", error=f"Target path does not exist: {target_path}").model_dump()
    try:
        proc = subprocess.run(["bandit", "-r", str(target), "-f", "json", "-q"],
            capture_output=True, text=True, timeout=60, check=False)
    except subprocess.TimeoutExpired:
        return AuditReport(status="ERROR", error="Bandit scan timed out after 60 seconds.").model_dump()
    except OSError as exc:
        return AuditReport(status="ERROR", error=f"Cannot run Bandit: {exc}").model_dump()
    if proc.returncode not in (0, 1):
        return AuditReport(status="ERROR", error=f"Bandit exited {proc.returncode}: {proc.stderr[-500:]}").model_dump()
    try:
        payload = json.loads(proc.stdout or "{}")
    except json.JSONDecodeError as exc:
        return AuditReport(status="ERROR", error=f"Invalid Bandit JSON: {exc}").model_dump()

    findings: list[Finding] = []
    for item in payload.get("results", [])[:100]:
        raw_severity = str(item.get("issue_severity", "LOW")).upper()
        severity: Literal["HIGH", "MEDIUM", "LOW"] = raw_severity if raw_severity in {"HIGH", "MEDIUM", "LOW"} else "LOW"
        abs_file = Path(item.get("filename", "")).resolve()
        try:
            relative = str(abs_file.relative_to(WORKSPACE_ROOT))
        except ValueError:
            relative = str(abs_file)
        findings.append(Finding(rule_id=str(item.get("test_id", "BANDIT")), severity=severity,
            file=relative, line=int(item.get("line_number", 0)),
            message=str(item.get("issue_text", "")), snippet=str(item.get("code", "")).strip()[:160]))
    metrics = payload.get("metrics", {})
    files_scanned = sum(int(value) for key, value in metrics.items() if key.endswith(".loc") and isinstance(value, (int, float)))
    return AuditReport(status="FINDINGS" if findings else "CLEAN", files_scanned=files_scanned,
        finding_count=len(findings), findings=findings).model_dump()


if __name__ == "__main__":
    mcp.run(transport="stdio")
