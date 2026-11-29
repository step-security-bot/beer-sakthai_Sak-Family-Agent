"""The ``wiki`` command group: manage documentation, GitHub Wiki, and LLM Knowledge Base."""

from __future__ import annotations

import datetime
import json
import re
import shutil
import sys
from pathlib import Path
from typing import Any

import click


def sanitize_wiki_filename(filename: str) -> str:
    """Sanitize a filename for GitHub Wiki."""
    name = Path(filename).stem
    clean = name.replace("-", " ").replace("_", " ").title()
    return f"{clean}.md"


def validate_wikilinks(docs_dir: Path) -> dict[str, Any]:
    """Validate all wikilinks and standard links across Markdown documentation.

    Returns a dictionary containing:
    - valid (bool): True if zero broken links
    - total_pages (int): Count of markdown files found
    - total_links (int): Count of wikilinks scanned
    - broken_links (list[dict]): Details of broken links
    - orphaned_pages (list[str]): Pages not linked from any other page
    - pages (list[str]): List of relative file paths
    """
    if not docs_dir.exists():
        return {
            "valid": False,
            "total_pages": 0,
            "total_links": 0,
            "broken_links": [{"error": f"Docs directory does not exist: {docs_dir}"}],
            "orphaned_pages": [],
            "pages": [],
        }

    markdown_files = sorted(docs_dir.glob("**/*.md"))
    known_stems: dict[str, Path] = {}
    known_rel_paths: set[str] = set()

    for doc in markdown_files:
        stem_lower = doc.stem.lower()
        known_stems[stem_lower] = doc
        rel_posix = doc.relative_to(docs_dir).as_posix().lower()
        known_rel_paths.add(rel_posix)
        if rel_posix.endswith(".md"):
            known_rel_paths.add(rel_posix[:-3])

    # Special virtual targets
    special_targets = {"home", "_sidebar", "_footer", "readme"}
    repo_root = docs_dir.resolve().parent

    wikilink_pattern = re.compile(r"\[\[([^\]|]+)(?:\|([^\]]+))?\]\]")
    md_link_pattern = re.compile(r"\[([^\]]+)\]\(([^)]+)\)")

    broken_links: list[dict[str, Any]] = []
    referenced_stems: set[str] = set()
    total_links = 0

    def _strip_markdown_code(raw: str) -> str:
        # Preserve newlines in fenced blocks so line numbers stay accurate
        def replace_fence(m: re.Match[str]) -> str:
            return "\n" * m.group(0).count("\n")

        no_fences = re.sub(r"```[\s\S]*?```", replace_fence, raw)
        return re.sub(r"`[^`\n]+`", "", no_fences)

    for doc in markdown_files:
        content = doc.read_text(encoding="utf-8")
        rel_src = doc.relative_to(docs_dir).as_posix()
        stripped_content = _strip_markdown_code(content)
        lines = stripped_content.splitlines()

        for line_no, line in enumerate(lines, start=1):
            # Normalize escaped pipes (used inside markdown table cells)
            clean_line = line.replace(r"\|", "|")

            # Check wikilinks
            for match in wikilink_pattern.finditer(clean_line):
                total_links += 1
                part1 = match.group(1).strip()
                part2 = match.group(2).strip() if match.group(2) else None

                # Canonical Gollum format is [[Display Text|Target-Page]]
                # If only one part provided: [[Target-Page]]
                if part2:
                    display_text = part1
                    target = part2
                else:
                    display_text = part1
                    target = part1

                # Strip anchor if present
                clean_target = target.split("#")[0].strip()
                if not clean_target:
                    # Same-page anchor: [[#heading]] or [[Display|#heading]]
                    continue

                clean_target_lower = clean_target.lower()
                clean_target_stem = Path(clean_target).stem.lower()

                # Check if target exists
                is_valid = (
                    clean_target_lower in special_targets
                    or clean_target_lower in known_stems
                    or clean_target_stem in known_stems
                    or clean_target_lower in known_rel_paths
                    or (docs_dir / clean_target).exists()
                    or (docs_dir / f"{clean_target}.md").exists()
                    or (docs_dir / "images" / clean_target).exists()
                    or clean_target.startswith("http://")
                    or clean_target.startswith("https://")
                )

                if is_valid:
                    referenced_stems.add(clean_target_stem)
                    referenced_stems.add(clean_target_lower)
                else:
                    broken_links.append(
                        {
                            "source_file": rel_src,
                            "line": line_no,
                            "display_text": display_text,
                            "target": target,
                        }
                    )

            # Check standard relative markdown links
            for match in md_link_pattern.finditer(clean_line):
                url = match.group(2).strip()
                if url.startswith(("http://", "https://", "mailto:", "#")):
                    continue
                url_clean = url.split("#")[0].strip()
                if not url_clean:
                    continue

                # Strip file:// prefix if targeting local workspace
                if url_clean.startswith("file://"):
                    file_path_str = url_clean[len("file://") :]
                    if Path(file_path_str).exists():
                        continue
                    # Check relative if file_path_str contains repo name
                    if "Sak-Family-Agent/" in file_path_str:
                        rel_after_repo = file_path_str.split("Sak-Family-Agent/")[-1]
                        if (repo_root / rel_after_repo).exists():
                            continue

                # Resolve relative to current doc parent
                resolved_rel = (doc.parent / url_clean).resolve()
                alt_docs = (docs_dir / url_clean).resolve()
                alt_repo = (repo_root / url_clean.lstrip("/")).resolve()

                if (
                    resolved_rel.exists()
                    or (doc.parent / f"{url_clean}.md").exists()
                    or alt_docs.exists()
                    or (docs_dir / f"{url_clean}.md").exists()
                    or alt_repo.exists()
                    or (repo_root / f"{url_clean.lstrip('/')}.md").exists()
                ):
                    target_stem = Path(url_clean).stem.lower()
                    referenced_stems.add(target_stem)
                else:
                    broken_links.append(
                        {
                            "source_file": rel_src,
                            "line": line_no,
                            "display_text": match.group(1),
                            "target": url,
                        }
                    )

    orphaned_pages: list[str] = []
    for doc in markdown_files:
        stem_lower = doc.stem.lower()
        rel_posix = doc.relative_to(docs_dir).as_posix()
        if stem_lower in special_targets:
            continue
        if stem_lower not in referenced_stems and doc.name.lower() not in referenced_stems:
            orphaned_pages.append(rel_posix)

    return {
        "valid": len(broken_links) == 0,
        "total_pages": len(markdown_files),
        "total_links": total_links,
        "broken_links": broken_links,
        "orphaned_pages": sorted(orphaned_pages),
        "pages": [p.relative_to(docs_dir).as_posix() for p in markdown_files],
    }


def generate_sidebar(doc_files: list[Path], docs_root: Path) -> str:
    """Generate Markdown for GitHub Wiki _Sidebar.md."""
    lines = [
        "## House of Sak Documentation",
        "",
        "- [[Home]]",
        "",
        "### Core Guides",
    ]

    sorted_files = sorted(doc_files, key=lambda p: p.name.lower())
    for doc in sorted_files:
        if doc.name.lower() in {"readme.md", "_sidebar.md", "_footer.md", "home.md"}:
            continue
        rel = doc.relative_to(docs_root)
        display_name = rel.stem.replace("-", " ").replace("_", " ").title()
        wiki_target = rel.stem
        lines.append(f"- [[{display_name}|{wiki_target}]]")

    lines.append("")
    return "\n".join(lines)


def sync_docs_to_wiki(docs_dir: Path, wiki_dir: Path) -> list[str]:
    """Copy and transform Markdown files and assets from docs_dir to wiki_dir."""
    if not docs_dir.exists():
        raise FileNotFoundError(f"Source docs directory not found: {docs_dir}")
    wiki_dir.mkdir(parents=True, exist_ok=True)

    synced_files: list[str] = []

    # Sync images if present
    images_src = docs_dir / "images"
    if images_src.exists():
        images_dest = wiki_dir / "images"
        images_dest.mkdir(parents=True, exist_ok=True)
        for img in sorted(images_src.glob("**/*")):
            if img.is_file():
                rel = img.relative_to(images_src)
                target = images_dest / rel
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(img, target)
                synced_files.append(f"images/{rel.as_posix()}")

    markdown_files = list(docs_dir.glob("**/*.md"))

    for doc in markdown_files:
        dest_filename = f"{doc.stem}.md" if doc.name.lower() != "home.md" else "Home.md"
        dest_path = wiki_dir / dest_filename
        content = doc.read_text(encoding="utf-8")

        # Rewrite standard relative markdown links [text](./other.md) -> [[text|other]]
        # Canonical Gollum standard: [[Display Text|Target]]
        rewritten = re.sub(
            r"\[([^\]]+)\]\((?:\./)?(?:[a-zA-Z0-9_\-\./]+/)?([a-zA-Z0-9_\-]+)\.md\)",
            r"[[\1|\2]]",
            content,
        )

        dest_path.write_text(rewritten, encoding="utf-8")
        synced_files.append(dest_filename)

    # Generate or copy Home.md if not already synced from docs
    home_file = wiki_dir / "Home.md"
    if not home_file.exists():
        docs_home = docs_dir / "Home.md"
        if docs_home.exists():
            home_file.write_text(docs_home.read_text(encoding="utf-8"), encoding="utf-8")
        else:
            docs_readme = docs_dir / "README.md"
            if docs_readme.exists():
                home_file.write_text(docs_readme.read_text(encoding="utf-8"), encoding="utf-8")
            else:
                home_content = (
                    "# House of Sak — Agent Workspace\n\n"
                    "Welcome to the official **House of Sak** documentation wiki.\n\n"
                    "> Dream → Hope → Care → Joy → Trust → Growth\n\n"
                    "Please navigate using the sidebar on the right.\n"
                )
                home_file.write_text(home_content, encoding="utf-8")
        synced_files.append("Home.md")

    # Generate or copy _Sidebar.md
    sidebar_file = wiki_dir / "_Sidebar.md"
    docs_sidebar = docs_dir / "_Sidebar.md"
    if docs_sidebar.exists():
        sidebar_file.write_text(docs_sidebar.read_text(encoding="utf-8"), encoding="utf-8")
    else:
        sidebar_content = generate_sidebar(markdown_files, docs_dir)
        sidebar_file.write_text(sidebar_content, encoding="utf-8")
    synced_files.append("_Sidebar.md")

    # Copy _Footer.md if present
    docs_footer = docs_dir / "_Footer.md"
    if docs_footer.exists():
        footer_file = wiki_dir / "_Footer.md"
        footer_file.write_text(docs_footer.read_text(encoding="utf-8"), encoding="utf-8")
        synced_files.append("_Footer.md")

    return sorted(set(synced_files))


def init_wiki_structure(docs_dir: Path) -> list[Path]:
    """Scaffold documentation directories and knowledge base structure."""
    created: list[Path] = []
    docs_dir.mkdir(parents=True, exist_ok=True)

    home_file = docs_dir / "Home.md"
    if not home_file.exists():
        home_file.write_text(
            "# House of Sak — Agent Workspace\n\n"
            "Welcome to the official **House of Sak** documentation wiki.\n\n"
            "> Dream → Hope → Care → Joy → Trust → Growth\n",
            encoding="utf-8",
        )
        created.append(home_file)

    sidebar_file = docs_dir / "_Sidebar.md"
    if not sidebar_file.exists():
        sidebar_file.write_text(
            "## House of Sak\n\n- [[Home]]\n",
            encoding="utf-8",
        )
        created.append(sidebar_file)

    kb_dir = docs_dir / "knowledge-base"
    kb_dir.mkdir(parents=True, exist_ok=True)

    schema_file = kb_dir / "SCHEMA.md"
    if not schema_file.exists():
        schema_file.write_text(
            "# Knowledge Base Schema\n\n"
            "## Architecture\n"
            "- `raw/`: Unaltered source artifacts, research notes, and transcripts.\n"
            "- `entities/`: Structured entity nodes (people, systems, tools, projects).\n"
            "- `concepts/`: Synthesis documents and conceptual abstractions.\n"
            "- `queries/`: Cached multi-agent queries and synthesis syntheses.\n"
            "- `log.md`: Chronological write log for provenance.\n"
            "- `index.md`: Master catalog of all indexed knowledge items.\n",
            encoding="utf-8",
        )
        created.append(schema_file)

    index_file = kb_dir / "index.md"
    if not index_file.exists():
        index_file.write_text(
            "# Knowledge Base Index\n\nMaster catalog of entities, concepts, and raw sources.\n\n"
            "## Entities\n\n## Concepts\n\n## Raw Sources\n",
            encoding="utf-8",
        )
        created.append(index_file)

    log_file = kb_dir / "log.md"
    if not log_file.exists():
        log_file.write_text(
            "# Knowledge Base Log\n\nProvenance log tracking all knowledge base operations.\n\n",
            encoding="utf-8",
        )
        created.append(log_file)

    for subdir in ("entities", "concepts", "queries", "raw"):
        subpath = kb_dir / subdir
        subpath.mkdir(parents=True, exist_ok=True)
        keep = subpath / ".gitkeep"
        if not keep.exists():
            keep.touch()
            created.append(keep)

    return created


def ingest_knowledge_item(
    docs_dir: Path,
    source_path: Path,
    title: str,
    category: str,
    tags: list[str],
) -> Path:
    """Ingest a file into knowledge-base/raw/{category}/ and log it."""
    if not source_path.exists():
        raise FileNotFoundError(f"Source file not found: {source_path}")

    kb_dir = docs_dir / "knowledge-base"
    dest_dir = kb_dir / "raw" / category
    dest_dir.mkdir(parents=True, exist_ok=True)

    slug = re.sub(r"[^a-zA-Z0-9_\-]+", "-", title.lower()).strip("-") or "item"
    dest_file = dest_dir / f"{slug}.md"

    raw_content = source_path.read_text(encoding="utf-8", errors="replace")
    date_str = datetime.date.today().isoformat()

    frontmatter = [
        "---",
        f"title: {title}",
        f"category: {category}",
        f"tags: {json.dumps(tags)}",
        f"date: {date_str}",
        f"source: {source_path.name}",
        "---",
        "",
    ]
    dest_file.write_text("\n".join(frontmatter) + raw_content, encoding="utf-8")

    # Update log.md
    log_file = kb_dir / "log.md"
    if log_file.exists():
        log_entry = (
            f"- {date_str}: Ingested '[[{title}|{slug}]]' into raw/{category}/ "
            f"with tags: {', '.join(tags)}\n"
        )
        with log_file.open("a", encoding="utf-8") as f:
            f.write(log_entry)

    # Update index.md
    index_file = kb_dir / "index.md"
    if index_file.exists():
        index_content = index_file.read_text(encoding="utf-8")
        raw_section = "## Raw Sources\n"
        entry_line = f"- [[{title}|{slug}]] ({category}) — {date_str}\n"
        if raw_section in index_content:
            new_content = index_content.replace(raw_section, raw_section + entry_line)
            index_file.write_text(new_content, encoding="utf-8")

    return dest_file


def query_knowledge_base(docs_dir: Path, query_term: str) -> list[dict[str, Any]]:
    """Search for query_term across documentation and knowledge base."""
    matches: list[dict[str, Any]] = []
    query_lower = query_term.lower()

    for doc in sorted(docs_dir.glob("**/*.md")):
        content = doc.read_text(encoding="utf-8", errors="replace")
        if query_lower in content.lower():
            lines = content.splitlines()
            matching_lines: list[str] = []
            for line in lines:
                if query_lower in line.lower():
                    matching_lines.append(line.strip())
                    if len(matching_lines) >= 3:
                        break
            matches.append(
                {
                    "file": doc.relative_to(docs_dir).as_posix(),
                    "title": doc.stem.replace("-", " ").title(),
                    "snippets": matching_lines,
                }
            )
    return matches


@click.group(name="wiki")
def wiki_cmd() -> None:
    """Manage House of Sak documentation, GitHub Wiki, and LLM Knowledge Base."""


@wiki_cmd.command("status")
@click.option(
    "--docs-dir",
    type=click.Path(path_type=Path),
    default=Path("docs"),
    help="Path to documentation directory (default: docs).",
)
@click.option("--json", "as_json", is_flag=True, help="Emit status as JSON.")
def wiki_status(docs_dir: Path, as_json: bool) -> None:
    """Display documentation, wiki pages, and knowledge base statistics."""
    report = validate_wikilinks(docs_dir)
    kb_dir = docs_dir / "knowledge-base"
    kb_counts = {
        "entities": len(list((kb_dir / "entities").glob("*.md"))) if kb_dir.exists() else 0,
        "concepts": len(list((kb_dir / "concepts").glob("*.md"))) if kb_dir.exists() else 0,
        "raw": len(list((kb_dir / "raw").glob("**/*.md"))) if kb_dir.exists() else 0,
        "queries": len(list((kb_dir / "queries").glob("*.md"))) if kb_dir.exists() else 0,
    }
    report["knowledge_base"] = kb_counts

    if as_json:
        click.echo(json.dumps(report, indent=2))
        return

    click.echo("# Wiki & Documentation Status")
    click.echo(f"  Docs Root:       {docs_dir.resolve()}")
    click.echo(f"  Total Pages:     {report['total_pages']}")
    click.echo(f"  Total Wikilinks: {report['total_links']}")
    click.echo(f"  Broken Links:    {len(report['broken_links'])}")
    click.echo(f"  Orphaned Pages:  {len(report['orphaned_pages'])}")
    click.echo("\n# Knowledge Base Entities")
    for category, count in kb_counts.items():
        click.echo(f"  {category.title():<12}: {count}")


@wiki_cmd.command("lint")
@click.option(
    "--docs-dir",
    type=click.Path(path_type=Path),
    default=Path("docs"),
    help="Path to documentation directory (default: docs).",
)
def wiki_lint(docs_dir: Path) -> None:
    """Check documentation for broken wikilinks, malformed syntax, or orphaned pages."""
    report = validate_wikilinks(docs_dir)

    if not report["valid"]:
        click.echo(
            f"❌ Wiki lint failed: {len(report['broken_links'])} broken links found in {docs_dir}:",
            err=True,
        )
        for issue in report["broken_links"]:
            click.echo(
                f"  - {issue.get('source_file')}:{issue.get('line')}: "
                f"target '{issue.get('target')}' (text: '{issue.get('display_text')}') not found",
                err=True,
            )
        sys.exit(1)

    click.echo(
        f"✅ Wiki link lint passed: 0 broken links across {report['total_pages']} pages "
        f"({report['total_links']} links verified)."
    )
    if report["orphaned_pages"]:
        click.echo(f"ℹ️  Note: {len(report['orphaned_pages'])} unlinked orphaned pages detected.")


@wiki_cmd.command("sync")
@click.option(
    "--docs-dir",
    type=click.Path(path_type=Path),
    default=Path("docs"),
    help="Path to source documentation directory (default: docs).",
)
@click.option(
    "--wiki-dir",
    type=click.Path(path_type=Path),
    required=True,
    help="Path to destination .wiki.git directory.",
)
@click.option(
    "--lint/--no-lint",
    default=True,
    help="Run link validation preflight check before syncing.",
)
def wiki_sync(docs_dir: Path, wiki_dir: Path, lint: bool) -> None:
    """Synchronize docs/ to GitHub Wiki with link transformation."""
    if lint:
        report = validate_wikilinks(docs_dir)
        if not report["valid"]:
            click.echo(
                f"❌ Wiki sync aborted: lint failed with {len(report['broken_links'])} broken links.",
                err=True,
            )
            sys.exit(1)

    synced = sync_docs_to_wiki(docs_dir, wiki_dir)
    click.echo(f"✅ Successfully synced {len(synced)} documentation pages to wiki: {wiki_dir}")


@wiki_cmd.command("init")
@click.option(
    "--docs-dir",
    type=click.Path(path_type=Path),
    default=Path("docs"),
    help="Path to documentation directory to scaffold (default: docs).",
)
def wiki_init(docs_dir: Path) -> None:
    """Scaffold wiki documentation and LLM Knowledge Base structure."""
    created = init_wiki_structure(docs_dir)
    click.echo(f"✅ Scaffolding complete for {docs_dir}: created {len(created)} items.")
    for path in created:
        click.echo(f"  + {path.relative_to(docs_dir)}")


@wiki_cmd.command("ingest")
@click.argument("file_path", type=click.Path(exists=True, path_type=Path))
@click.option(
    "--docs-dir",
    type=click.Path(path_type=Path),
    default=Path("docs"),
    help="Path to documentation directory (default: docs).",
)
@click.option("--title", required=True, help="Title of the ingested knowledge item.")
@click.option(
    "--category",
    default="articles",
    help="Category folder under raw/ (e.g. articles, papers, transcripts).",
)
@click.option("--tag", "tags", multiple=True, help="Tags for discovery and indexation.")
def wiki_ingest(
    docs_dir: Path, file_path: Path, title: str, category: str, tags: tuple[str, ...]
) -> None:
    """Ingest a source document into the LLM Knowledge Base."""
    dest = ingest_knowledge_item(
        docs_dir=docs_dir,
        source_path=file_path,
        title=title,
        category=category,
        tags=list(tags),
    )
    click.echo(f"✅ Ingested: {dest.relative_to(docs_dir)}")


@wiki_cmd.command("query")
@click.argument("query_term")
@click.option(
    "--docs-dir",
    type=click.Path(path_type=Path),
    default=Path("docs"),
    help="Path to documentation directory (default: docs).",
)
def wiki_query(docs_dir: Path, query_term: str) -> None:
    """Search documentation and LLM Knowledge Base for matching topics."""
    results = query_knowledge_base(docs_dir, query_term)
    if not results:
        click.echo(f"No results found for '{query_term}' in {docs_dir}")
        return

    click.echo(f"Found {len(results)} matches for '{query_term}':\n")
    for r in results:
        click.echo(f"📄 {r['title']} ({r['file']})")
        for snip in r["snippets"]:
            click.echo(f"   • {snip}")
        click.echo("")
