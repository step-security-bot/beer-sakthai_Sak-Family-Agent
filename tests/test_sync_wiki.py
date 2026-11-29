"""Unit tests for GitHub Wiki synchronizer helper."""

from __future__ import annotations

from pathlib import Path

import pytest

from scripts.sync_wiki import (
    generate_sidebar,
    main,
    sanitize_wiki_filename,
    sync_docs_to_wiki,
    validate_wikilinks,
)


def test_sanitize_wiki_filename() -> None:
    assert sanitize_wiki_filename("architecture-overview.md") == "Architecture Overview.md"
    assert sanitize_wiki_filename("docs/core_rules.md") == "Core Rules.md"


def test_generate_sidebar(tmp_path: Path) -> None:
    doc1 = tmp_path / "architecture.md"
    doc2 = tmp_path / "capabilities.md"
    doc3 = tmp_path / "home.md"
    doc1.touch()
    doc2.touch()
    doc3.touch()

    sidebar = generate_sidebar([doc1, doc2, doc3], tmp_path)
    assert "- [[Home]]" in sidebar
    assert "[[Architecture|architecture]]" in sidebar
    assert "[[Capabilities|capabilities]]" in sidebar
    # home.md should be skipped in the list since it's the home page
    assert "[[Home|home]]" not in sidebar


def test_sync_docs_to_wiki(tmp_path: Path) -> None:
    docs_dir = tmp_path / "docs"
    docs_dir.mkdir()
    wiki_dir = tmp_path / "wiki"

    (docs_dir / "getting-started.md").write_text(
        "# Getting Started\n\nSee [Architecture](./architecture.md).",
        encoding="utf-8",
    )
    (docs_dir / "architecture.md").write_text(
        "# Architecture\n\nDetails here.",
        encoding="utf-8",
    )

    synced = sync_docs_to_wiki(docs_dir, wiki_dir)
    assert "getting-started.md" in synced
    assert "architecture.md" in synced
    assert "Home.md" in synced
    assert "_Sidebar.md" in synced

    # Check content rewrite to canonical Gollum [[Display Text|Target]] format
    content = (wiki_dir / "getting-started.md").read_text(encoding="utf-8")
    assert "[[Architecture|architecture]]" in content


def test_sync_docs_missing_dir(tmp_path: Path) -> None:
    non_existent = tmp_path / "non_existent"
    with pytest.raises(FileNotFoundError):
        sync_docs_to_wiki(non_existent, tmp_path / "wiki")


def test_main_cli(tmp_path: Path) -> None:
    docs_dir = tmp_path / "docs"
    docs_dir.mkdir()
    (docs_dir / "guide.md").write_text("# Guide", encoding="utf-8")
    wiki_dir = tmp_path / "wiki"

    ret = main(["--docs-dir", str(docs_dir), "--wiki-dir", str(wiki_dir)])
    assert ret == 0
    assert (wiki_dir / "guide.md").exists()


def test_main_cli_missing_wiki_dir(tmp_path: Path) -> None:
    docs_dir = tmp_path / "docs"
    docs_dir.mkdir()
    with pytest.raises(SystemExit) as excinfo:
        main(["--docs-dir", str(docs_dir)])
    assert excinfo.value.code == 2


def test_sync_docs_with_images_and_footer(tmp_path: Path) -> None:
    docs_dir = tmp_path / "docs"
    docs_dir.mkdir()
    images_dir = docs_dir / "images" / "personas"
    images_dir.mkdir(parents=True)
    (images_dir / "sakjules.svg").write_text("<svg>sakjules</svg>", encoding="utf-8")
    (docs_dir / "_Footer.md").write_text("Custom Footer", encoding="utf-8")
    (docs_dir / "page.md").write_text("Hello [Sub Link](./nested/sub/target.md)", encoding="utf-8")

    wiki_dir = tmp_path / "wiki"
    synced = sync_docs_to_wiki(docs_dir, wiki_dir)

    assert "images/personas/sakjules.svg" in synced
    assert (wiki_dir / "images" / "personas" / "sakjules.svg").exists()
    assert "_Footer.md" in synced
    assert (wiki_dir / "_Footer.md").read_text(encoding="utf-8") == "Custom Footer"
    assert "[[Sub Link|target]]" in (wiki_dir / "page.md").read_text(encoding="utf-8")


def test_sync_docs_with_custom_home_and_sidebar(tmp_path: Path) -> None:
    docs_dir = tmp_path / "docs"
    docs_dir.mkdir()
    (docs_dir / "Home.md").write_text("# Official Custom Home", encoding="utf-8")
    (docs_dir / "_Sidebar.md").write_text("- [[Custom Sidebar]]", encoding="utf-8")

    wiki_dir = tmp_path / "wiki"
    synced = sync_docs_to_wiki(docs_dir, wiki_dir)

    assert "Home.md" in synced
    assert "_Sidebar.md" in synced
    assert (wiki_dir / "Home.md").read_text(encoding="utf-8") == "# Official Custom Home"
    assert (wiki_dir / "_Sidebar.md").read_text(encoding="utf-8") == "- [[Custom Sidebar]]"


def test_validate_wikilinks_unit(tmp_path: Path) -> None:
    docs_dir = tmp_path / "docs"
    docs_dir.mkdir()
    (docs_dir / "Home.md").write_text("# Home\n\n[[Valid|page1]]\n[[#anchor]]\n", encoding="utf-8")
    (docs_dir / "page1.md").write_text("# Page 1\n\n[Markdown Link](Home.md)", encoding="utf-8")

    report = validate_wikilinks(docs_dir)
    assert report["valid"] is True
    assert report["total_pages"] == 2
    assert report["total_links"] == 2
    assert len(report["broken_links"]) == 0

    # Add broken link
    (docs_dir / "broken.md").write_text("[[Missing Page|non-existent]]\n", encoding="utf-8")
    broken_report = validate_wikilinks(docs_dir)
    assert broken_report["valid"] is False
    assert len(broken_report["broken_links"]) == 1
    assert broken_report["broken_links"][0]["target"] == "non-existent"


def test_main_cli_lint_mode(tmp_path: Path) -> None:
    docs_dir = tmp_path / "docs"
    docs_dir.mkdir()
    (docs_dir / "Home.md").write_text("# Home\n\n[[Page|page]]", encoding="utf-8")
    (docs_dir / "page.md").write_text("# Page", encoding="utf-8")

    # Valid lint mode
    ret = main(["--docs-dir", str(docs_dir), "--lint"])
    assert ret == 0

    # Failing lint mode
    (docs_dir / "broken.md").write_text("[[Missing|bad-link]]", encoding="utf-8")
    fail_ret = main(["--docs-dir", str(docs_dir), "--lint"])
    assert fail_ret == 1
