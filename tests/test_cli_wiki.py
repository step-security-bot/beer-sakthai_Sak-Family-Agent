"""Unit tests for the 'sak wiki' CLI command group."""

from __future__ import annotations

import json
from pathlib import Path

from click.testing import CliRunner

from sakthai.cli import main


def test_wiki_help() -> None:
    runner = CliRunner()
    result = runner.invoke(main, ["wiki", "--help"])
    assert result.exit_code == 0
    assert (
        "Manage House of Sak documentation, GitHub Wiki, and LLM Knowledge Base." in result.output
    )
    assert "init" in result.output
    assert "lint" in result.output
    assert "sync" in result.output
    assert "status" in result.output
    assert "ingest" in result.output
    assert "query" in result.output


def test_wiki_status(tmp_path: Path) -> None:
    docs_dir = tmp_path / "docs"
    docs_dir.mkdir()
    (docs_dir / "Home.md").write_text("# Home\n\n[[Overview|architecture]]", encoding="utf-8")
    (docs_dir / "architecture.md").write_text("# Architecture", encoding="utf-8")

    runner = CliRunner()
    result = runner.invoke(main, ["wiki", "status", "--docs-dir", str(docs_dir)])
    assert result.exit_code == 0
    assert "Wiki & Documentation Status" in result.output
    assert "Total Pages:" in result.output
    assert "Total Wikilinks:" in result.output

    # JSON output
    json_result = runner.invoke(main, ["wiki", "status", "--docs-dir", str(docs_dir), "--json"])
    assert json_result.exit_code == 0
    data = json.loads(json_result.output)
    assert data["total_pages"] == 2
    assert "Home.md" in data["pages"]


def test_wiki_lint_clean(tmp_path: Path) -> None:
    docs_dir = tmp_path / "docs"
    docs_dir.mkdir()
    (docs_dir / "Home.md").write_text("# Home\n\n- [[Architecture|architecture]]", encoding="utf-8")
    (docs_dir / "architecture.md").write_text(
        "# Architecture\n\nBack to [[Home]]", encoding="utf-8"
    )
    (docs_dir / "_Sidebar.md").write_text(
        "- [[Home]]\n- [[Architecture|architecture]]", encoding="utf-8"
    )

    runner = CliRunner()
    result = runner.invoke(main, ["wiki", "lint", "--docs-dir", str(docs_dir)])
    assert result.exit_code == 0
    assert "0 broken links" in result.output


def test_wiki_lint_broken_link(tmp_path: Path) -> None:
    docs_dir = tmp_path / "docs"
    docs_dir.mkdir()
    (docs_dir / "Home.md").write_text(
        "# Home\n\n- [[NonExistent|does-not-exist]]", encoding="utf-8"
    )

    runner = CliRunner()
    result = runner.invoke(main, ["wiki", "lint", "--docs-dir", str(docs_dir)])
    assert result.exit_code != 0
    assert "does-not-exist" in result.output


def test_wiki_init(tmp_path: Path) -> None:
    target_docs = tmp_path / "custom_docs"
    runner = CliRunner()
    result = runner.invoke(main, ["wiki", "init", "--docs-dir", str(target_docs)])
    assert result.exit_code == 0
    assert (target_docs / "Home.md").exists()
    assert (target_docs / "_Sidebar.md").exists()
    assert (target_docs / "knowledge-base" / "SCHEMA.md").exists()
    assert (target_docs / "knowledge-base" / "index.md").exists()
    assert (target_docs / "knowledge-base" / "log.md").exists()


def test_wiki_ingest_and_query(tmp_path: Path) -> None:
    docs_dir = tmp_path / "docs"
    docs_dir.mkdir()
    kb_dir = docs_dir / "knowledge-base"
    kb_dir.mkdir()
    (kb_dir / "SCHEMA.md").write_text("# Schema", encoding="utf-8")
    (kb_dir / "index.md").write_text("# Index", encoding="utf-8")
    (kb_dir / "log.md").write_text("# Log\n", encoding="utf-8")

    runner = CliRunner()
    # Ingest a raw paper/note
    raw_file = tmp_path / "research_note.txt"
    raw_file.write_text(
        "Karpathy style LLM wiki pattern for persistent agent memory.", encoding="utf-8"
    )

    ingest_result = runner.invoke(
        main,
        [
            "wiki",
            "ingest",
            "--docs-dir",
            str(docs_dir),
            "--title",
            "Karpathy LLM Wiki",
            "--category",
            "articles",
            "--tag",
            "architecture",
            "--tag",
            "llm",
            str(raw_file),
        ],
    )
    assert ingest_result.exit_code == 0
    assert "Ingested:" in ingest_result.output

    # Query for "Karpathy"
    query_result = runner.invoke(main, ["wiki", "query", "--docs-dir", str(docs_dir), "Karpathy"])
    assert query_result.exit_code == 0
    assert "Karpathy" in query_result.output


def test_wiki_sync_cli(tmp_path: Path) -> None:
    docs_dir = tmp_path / "docs"
    docs_dir.mkdir()
    (docs_dir / "Home.md").write_text("# Home", encoding="utf-8")
    wiki_dir = tmp_path / "wiki"

    runner = CliRunner()
    result = runner.invoke(
        main,
        ["wiki", "sync", "--docs-dir", str(docs_dir), "--wiki-dir", str(wiki_dir)],
    )
    assert result.exit_code == 0
    assert (wiki_dir / "Home.md").exists()
