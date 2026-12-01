#!/usr/bin/env python3
"""Render active plan items and open milestones for the weekly maintenance report."""

from __future__ import annotations

import argparse
import html
import json
import re
from pathlib import Path
from typing import Any

_OPEN_TASK = re.compile(r"^- \[([ /])\] (.+)$")


def _milestone_count(milestone: dict[str, Any], key: str) -> int:
    value = milestone.get(key)
    return value if isinstance(value, int) and value >= 0 else 0


def _flatten_milestone_pages(data: Any) -> list[dict[str, Any]] | None:
    if data is None:
        return None
    if not isinstance(data, list):
        return []
    milestones = data
    if data and all(isinstance(page, list) for page in data):
        milestones = [item for page in data for item in page]
    return [item for item in milestones if isinstance(item, dict)]


def render_maintenance_report(plan_text: str, milestones: list[dict[str, Any]] | None) -> str:
    """Render unchecked PLAN.md tasks and open GitHub milestones as Markdown."""
    tasks: list[tuple[str, str, str]] = []
    heading = "PLAN.md"
    pending = 0
    in_progress = 0

    for line in plan_text.splitlines():
        if line.startswith("#"):
            heading = line.lstrip("#").strip() or "PLAN.md"
            continue
        match = _OPEN_TASK.match(line)
        if not match:
            continue
        state, description = match.groups()
        tasks.append((heading, state, description))
        if state == " ":
            pending += 1
        else:
            in_progress += 1

    lines = [
        "### Active backlog",
        f"- **Open items:** {len(tasks)} ({pending} pending, {in_progress} in progress)",
    ]
    if tasks:
        current_heading = ""
        for task_heading, state, description in tasks:
            if task_heading != current_heading:
                lines.append(f"\n#### {task_heading}")
                current_heading = task_heading
            checkbox = "/" if state == "/" else " "
            lines.append(f"- [{checkbox}] {description}")
    else:
        lines.append("No active PLAN.md checklist items.")

    lines.extend(["", "### Open GitHub milestones"])
    if milestones is None:
        lines.append("- **Open GitHub milestones:** unavailable (API request failed).")
    else:
        lines.append(f"- **Open GitHub milestones:** {len(milestones)}")
    if milestones:
        for milestone in milestones:
            raw_number = milestone.get("number")
            number = raw_number if isinstance(raw_number, int) and raw_number > 0 else "?"
            raw_title = str(milestone.get("title") or "Untitled milestone")
            title = html.escape(" ".join(raw_title.split()))
            issues = _milestone_count(milestone, "open_issues")
            lines.append(f"- #{number} · {title} — {issues} open issues")
    elif milestones is not None:
        lines.append("No open GitHub milestones.")
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plan", type=Path, default=Path("PLAN.md"))
    parser.add_argument("--milestones", type=Path, required=True)
    args = parser.parse_args()

    plan_text = args.plan.read_text(encoding="utf-8")
    milestones = _flatten_milestone_pages(json.loads(args.milestones.read_text(encoding="utf-8")))
    print(render_maintenance_report(plan_text, milestones))


if __name__ == "__main__":
    main()
