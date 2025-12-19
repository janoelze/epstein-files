#!/usr/bin/env -S uv run
# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""
Build the GitHub Pages site from OCR output.
Generates a JSON index of all markdown files for the browser.
"""

import argparse
import json
import sys
from pathlib import Path


def build_index(output_dir: Path, docs_dir: Path) -> int:
    """Build the files.json index from markdown files."""

    md_files = list(output_dir.rglob("*.md"))

    if not md_files:
        print(f"No markdown files found in {output_dir}")
        return 0

    documents = []

    for md_file in sorted(md_files):
        content = md_file.read_text(encoding='utf-8', errors='ignore')

        # Get preview (first 300 chars after the header)
        lines = content.split('\n')
        text_lines = [l for l in lines if l.strip() and not l.startswith('#') and not l.startswith('*Source:') and l != '---']
        preview = ' '.join(text_lines)[:300]

        documents.append({
            'name': md_file.stem,
            'preview': preview,
            'content': content
        })

    # Write JSON index
    docs_dir.mkdir(parents=True, exist_ok=True)
    index_path = docs_dir / 'files.json'

    with open(index_path, 'w', encoding='utf-8') as f:
        json.dump(documents, f, ensure_ascii=False)

    print(f"Built index with {len(documents)} documents")
    print(f"Saved to {index_path}")

    return len(documents)


def main():
    parser = argparse.ArgumentParser(
        description="Build GitHub Pages site from OCR output."
    )
    parser.add_argument(
        "output_dir",
        type=Path,
        nargs='?',
        default=Path("output"),
        help="Directory containing OCR markdown files (default: output)"
    )
    parser.add_argument(
        "--docs-dir",
        type=Path,
        default=Path("docs"),
        help="Directory for GitHub Pages (default: docs)"
    )

    args = parser.parse_args()

    if not args.output_dir.exists():
        print(f"Error: Output directory does not exist: {args.output_dir}")
        print("Run the OCR pipeline first to generate markdown files.")
        sys.exit(1)

    count = build_index(args.output_dir, args.docs_dir)

    if count > 0:
        print(f"\nSite ready! To deploy:")
        print(f"  1. git add docs/")
        print(f"  2. git commit -m 'Update site'")
        print(f"  3. git push")


if __name__ == "__main__":
    main()
