#!/usr/bin/env -S uv run
# /// script
# requires-python = ">=3.10"
# dependencies = [
#     "pytesseract",
#     "pdf2image",
#     "Pillow",
# ]
# ///
"""
PDF OCR Pipeline
Extracts text from PDFs using OCR and saves to markdown files.
"""

import argparse
import os
import sys
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed

import pytesseract
from pdf2image import convert_from_path
from PIL import Image


def ocr_pdf(pdf_path: Path, output_dir: Path, preserve_structure: bool = True) -> tuple[Path, bool, str]:
    """
    Process a single PDF file with OCR and save as markdown.

    Returns:
        Tuple of (pdf_path, success, message)
    """
    try:
        # Convert PDF pages to images
        images = convert_from_path(pdf_path, dpi=300)

        # Extract text from each page
        text_parts = []
        for i, image in enumerate(images, 1):
            page_text = pytesseract.image_to_string(image)
            if page_text.strip():
                if len(images) > 1:
                    text_parts.append(f"## Page {i}\n\n{page_text}")
                else:
                    text_parts.append(page_text)

        full_text = "\n\n---\n\n".join(text_parts) if len(images) > 1 else (text_parts[0] if text_parts else "")

        # Determine output path
        if preserve_structure:
            # Preserve relative directory structure
            relative_path = pdf_path.relative_to(pdf_path.parents[len(pdf_path.parents) - 2])
            output_path = output_dir / relative_path.with_suffix('.md')
        else:
            output_path = output_dir / f"{pdf_path.stem}.md"

        # Create output directory if needed
        output_path.parent.mkdir(parents=True, exist_ok=True)

        # Write markdown file
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(f"# {pdf_path.stem}\n\n")
            f.write(f"*Source: {pdf_path.name}*\n\n")
            f.write("---\n\n")
            f.write(full_text if full_text else "*No text extracted*")

        return (pdf_path, True, f"Saved to {output_path}")

    except Exception as e:
        return (pdf_path, False, str(e))


def find_pdfs(input_dir: Path) -> list[Path]:
    """Find all PDF files in directory recursively."""
    return list(input_dir.rglob("*.pdf"))


def get_output_path(pdf_path: Path, output_dir: Path, flat: bool) -> Path:
    """Determine output path for a PDF."""
    if flat:
        return output_dir / f"{pdf_path.stem}.md"
    else:
        relative_path = pdf_path.relative_to(pdf_path.parents[len(pdf_path.parents) - 2])
        return output_dir / relative_path.with_suffix('.md')


def main():
    parser = argparse.ArgumentParser(
        description="Extract text from PDFs using OCR and save as markdown files."
    )
    parser.add_argument(
        "input_dir",
        type=Path,
        help="Directory containing PDF files"
    )
    parser.add_argument(
        "output_dir",
        type=Path,
        help="Directory to save markdown files"
    )
    parser.add_argument(
        "--workers",
        type=int,
        default=4,
        help="Number of parallel workers (default: 4)"
    )
    parser.add_argument(
        "--flat",
        action="store_true",
        help="Output all files to a flat directory (no subdirectories)"
    )
    parser.add_argument(
        "--dpi",
        type=int,
        default=300,
        help="DPI for PDF rendering (default: 300)"
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="Maximum number of PDFs to process (default: all)"
    )
    parser.add_argument(
        "--no-skip",
        action="store_true",
        help="Re-process files even if output already exists"
    )

    args = parser.parse_args()

    # Validate input directory
    if not args.input_dir.exists():
        print(f"Error: Input directory does not exist: {args.input_dir}")
        sys.exit(1)

    # Create output directory
    args.output_dir.mkdir(parents=True, exist_ok=True)

    # Find all PDFs
    pdfs = find_pdfs(args.input_dir)
    if not pdfs:
        print("No PDF files found in input directory.")
        sys.exit(0)

    total_found = len(pdfs)

    # Filter out already processed files
    if not args.no_skip:
        pdfs = [p for p in pdfs if not get_output_path(p, args.output_dir, args.flat).exists()]
        skipped = total_found - len(pdfs)
        if skipped > 0:
            print(f"Skipping {skipped} already processed files")

    # Apply limit if specified
    if args.limit and args.limit < len(pdfs):
        pdfs = pdfs[:args.limit]

    if not pdfs:
        print("No new PDFs to process.")
        sys.exit(0)

    print(f"Found {total_found} PDF files, processing {len(pdfs)}")
    print(f"Output directory: {args.output_dir}")
    print(f"Using {args.workers} workers\n")

    # Process PDFs
    completed = 0
    failed = 0

    with ThreadPoolExecutor(max_workers=args.workers) as executor:
        futures = {
            executor.submit(ocr_pdf, pdf, args.output_dir, not args.flat): pdf
            for pdf in pdfs
        }

        for future in as_completed(futures):
            pdf_path, success, message = future.result()
            completed += 1

            if success:
                print(f"[{completed}/{len(pdfs)}] OK: {pdf_path.name}")
            else:
                failed += 1
                print(f"[{completed}/{len(pdfs)}] FAILED: {pdf_path.name} - {message}")

    print(f"\nComplete! Processed {len(pdfs)} files ({failed} failures)")


if __name__ == "__main__":
    main()
