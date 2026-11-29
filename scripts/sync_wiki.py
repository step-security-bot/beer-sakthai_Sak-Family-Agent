"""GitHub Wiki synchronization helper for House of Sak."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

# Path resolution per repository guidelines:
REPO_ROOT = Path(__file__).resolve().parent.parent
if "sakthai" not in sys.modules:
    try:
        import sakthai  # noqa: F401
    except ImportError:
        sys.path.insert(0, str(REPO_ROOT / "personas" / "sakthai"))

from sakthai.cli.wiki import (  # noqa: E402
    generate_sidebar,
    sanitize_wiki_filename,
    sync_docs_to_wiki,
    validate_wikilinks,
)

__all__ = [
    "generate_sidebar",
    "main",
    "sanitize_wiki_filename",
    "sync_docs_to_wiki",
    "validate_wikilinks",
]


def main(argv: list[str] | None = None) -> int:
    """CLI entrypoint for wiki synchronizer."""
    parser = argparse.ArgumentParser(description="Synchronize repository docs to GitHub Wiki.")
    parser.add_argument(
        "--docs-dir",
        type=Path,
        default=Path("docs"),
        help="Source directory containing Markdown documentation (default: docs).",
    )
    parser.add_argument(
        "--wiki-dir",
        type=Path,
        required=False,
        default=None,
        help="Target directory where .wiki.git is cloned.",
    )
    parser.add_argument(
        "--lint",
        action="store_true",
        help="Validate wikilinks and report broken links without syncing.",
    )
    args = parser.parse_args(argv)

    if args.lint:
        report = validate_wikilinks(args.docs_dir)
        if not report["valid"]:
            print(
                f"❌ Wiki lint failed: {len(report['broken_links'])} broken links found in {args.docs_dir}:",
                file=sys.stderr,
            )
            for issue in report["broken_links"]:
                print(
                    f"  - {issue.get('source_file')}:{issue.get('line')}: "
                    f"target '{issue.get('target')}' (text: '{issue.get('display_text')}') not found",
                    file=sys.stderr,
                )
            return 1
        print(
            f"✅ Wiki link lint passed: 0 broken links across {report['total_pages']} pages "
            f"({report['total_links']} links verified)."
        )
        if report["orphaned_pages"]:
            print(f"ℹ️  Note: {len(report['orphaned_pages'])} unlinked orphaned pages detected.")
        if args.wiki_dir is None:
            return 0

    if args.wiki_dir is None:
        parser.error("--wiki-dir is required when not in standalone --lint mode.")

    synced = sync_docs_to_wiki(args.docs_dir, args.wiki_dir)
    print(f"Successfully synced {len(synced)} documentation pages to wiki: {args.wiki_dir}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
