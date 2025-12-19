#!/usr/bin/env -S uv run
# /// script
# requires-python = ">=3.10"
# dependencies = [
#     "pdf2image",
#     "Pillow",
# ]
# ///
"""
PDF to PNG Exporter
Converts each page of PDFs to PNG images.
"""

import argparse
import sys
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed

from pdf2image import convert_from_path


def export_pdf_to_png(pdf_path: Path, output_dir: Path, dpi: int = 150) -> tuple[Path, bool, str]:
    """
    Export all pages of a PDF to PNG images.

    Returns:
        Tuple of (pdf_path, success, message)
    """
    try:
        # Create output subdirectory matching PDF name
        pdf_output_dir = output_dir / pdf_path.stem
        pdf_output_dir.mkdir(parents=True, exist_ok=True)

        # Check if already exported
        existing = list(pdf_output_dir.glob("*.png"))
        if existing:
            return (pdf_path, True, f"Skipped (already has {len(existing)} pages)")

        # Convert PDF pages to images
        images = convert_from_path(pdf_path, dpi=dpi)

        # Save each page
        for i, image in enumerate(images, 1):
            output_path = pdf_output_dir / f"page_{i:03d}.png"
            image.save(output_path, "PNG")

        return (pdf_path, True, f"Exported {len(images)} pages")

    except Exception as e:
        return (pdf_path, False, str(e))


def find_pdfs(input_dir: Path) -> list[Path]:
    """Find all PDF files in directory recursively."""
    return list(input_dir.rglob("*.pdf"))


def main():
    parser = argparse.ArgumentParser(
        description="Export PDF pages to PNG images."
    )
    parser.add_argument(
        "input_dir",
        type=Path,
        help="Directory containing PDF files"
    )
    parser.add_argument(
        "output_dir",
        type=Path,
        help="Directory to save PNG images"
    )
    parser.add_argument(
        "--workers",
        type=int,
        default=4,
        help="Number of parallel workers (default: 4)"
    )
    parser.add_argument(
        "--dpi",
        type=int,
        default=150,
        help="DPI for PNG output (default: 150)"
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="Maximum number of PDFs to process (default: all)"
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

    # Apply limit if specified
    if args.limit and args.limit < len(pdfs):
        pdfs = pdfs[:args.limit]

    print(f"Found {total_found} PDF files, processing {len(pdfs)}")
    print(f"Output directory: {args.output_dir}")
    print(f"DPI: {args.dpi}")
    print(f"Using {args.workers} workers\n")

    # Process PDFs
    completed = 0
    failed = 0

    with ThreadPoolExecutor(max_workers=args.workers) as executor:
        futures = {
            executor.submit(export_pdf_to_png, pdf, args.output_dir, args.dpi): pdf
            for pdf in pdfs
        }

        for future in as_completed(futures):
            pdf_path, success, message = future.result()
            completed += 1

            if success:
                print(f"[{completed}/{len(pdfs)}] OK: {pdf_path.name} - {message}")
            else:
                failed += 1
                print(f"[{completed}/{len(pdfs)}] FAILED: {pdf_path.name} - {message}")

    print(f"\nComplete! Processed {len(pdfs)} files ({failed} failures)")


if __name__ == "__main__":
    main()
