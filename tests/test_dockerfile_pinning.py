"""Dockerfiles must stay pinned: Scorecard's Pinned-Dependencies check re-scans them.

Alerts #21882 (``FROM python:3.12-slim`` with no digest) and #21883 (an unpinned
``pip install .``) were both raised against ``services/sak-mcp-gateway/Dockerfile``.
These tests keep every Dockerfile's base image pinned by digest and keep the
gateway's Python installs hash-locked, so a regression fails here and not on the
Security tab a day later.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
GATEWAY_DOCKERFILE = REPO_ROOT / "services" / "sak-mcp-gateway" / "Dockerfile"

_SKIP_DIRS = {".git", ".venv", "node_modules", "build", "dist"}
_DIGEST = re.compile(r"@sha256:[0-9a-f]{64}\b")


def _dockerfiles() -> list[Path]:
    return sorted(
        p
        for p in REPO_ROOT.rglob("Dockerfile*")
        if p.is_file() and not _SKIP_DIRS.intersection(p.relative_to(REPO_ROOT).parts)
    )


def _logical_lines(path: Path) -> list[str]:
    """Dockerfile instructions with backslash continuations joined, comments dropped."""
    lines: list[str] = []
    buffer = ""
    for raw in path.read_text(encoding="utf-8").splitlines():
        stripped = raw.strip()
        if not buffer and (not stripped or stripped.startswith("#")):
            continue
        if stripped.endswith("\\"):
            buffer += stripped[:-1] + " "
            continue
        lines.append((buffer + stripped).strip())
        buffer = ""
    if buffer:
        lines.append(buffer.strip())
    return lines


def _from_images(path: Path) -> list[str]:
    """The image of each ``FROM`` line, ignoring ``--platform`` flags and ``AS`` aliases."""
    stages: list[str] = []
    for line in _logical_lines(path):
        if not line.upper().startswith("FROM "):
            continue
        parts = [p for p in line.split()[1:] if not p.startswith("--")]
        if parts:
            stages.append(parts[0])
    return stages


def test_dockerfiles_are_found() -> None:
    assert GATEWAY_DOCKERFILE in _dockerfiles()


@pytest.mark.parametrize("dockerfile", _dockerfiles(), ids=lambda p: str(p.relative_to(REPO_ROOT)))
def test_base_images_are_pinned_by_digest(dockerfile: Path) -> None:
    """Every ``FROM`` names its image by digest, not just a movable tag (alert #21882)."""
    images = _from_images(dockerfile)
    assert images, f"{dockerfile} has no FROM line"
    stage_names = {
        line.split()[-1]
        for line in _logical_lines(dockerfile)
        if line.upper().startswith("FROM ") and " AS " in line.upper()
    }
    for image in images:
        if image.lower() == "scratch" or image in stage_names:
            continue
        assert _DIGEST.search(image), f"{dockerfile}: base image {image!r} is not pinned by digest"


def test_gateway_external_images_are_pinned_by_digest() -> None:
    """An image copied in with ``COPY --from=<image>`` is a dependency too."""
    stage_names = {
        line.split()[-1]
        for line in _logical_lines(GATEWAY_DOCKERFILE)
        if line.upper().startswith("FROM ") and " AS " in line.upper()
    }
    for line in _logical_lines(GATEWAY_DOCKERFILE):
        match = re.match(r"COPY\s+.*--from=(\S+)", line, re.IGNORECASE)
        if match and match.group(1) not in stage_names and not match.group(1).isdigit():
            assert _DIGEST.search(match.group(1)), f"unpinned COPY --from image: {line}"


def test_gateway_pip_installs_are_hash_locked() -> None:
    """Every ``pip install`` is hash-checked, or installs only this project (alert #21883).

    ``pip install .`` resolves the project's dependencies by version, which is what
    Scorecard flags. ``--require-hashes -r <exported lock>`` pins them, and
    ``--no-deps`` leaves nothing to resolve.
    """
    installs = [
        line for line in _logical_lines(GATEWAY_DOCKERFILE) if re.search(r"\bpip install\b", line)
    ]
    assert installs, "the gateway Dockerfile must install its dependencies"
    for line in installs:
        for command in re.split(r"&&|;", line):
            if not re.search(r"\bpip install\b", command):
                continue
            assert "--require-hashes" in command or "--no-deps" in command, (
                f"unpinned pip install: {command.strip()}"
            )


def test_gateway_installs_from_the_lock_not_the_version_ranges() -> None:
    """The hashes come from ``uv.lock``, which CI keeps in step with ``pyproject.toml``."""
    text = GATEWAY_DOCKERFILE.read_text(encoding="utf-8")
    assert "uv export" in text and "--frozen" in text
    assert "--require-hashes" in text
    assert (GATEWAY_DOCKERFILE.parent / "uv.lock").is_file()
