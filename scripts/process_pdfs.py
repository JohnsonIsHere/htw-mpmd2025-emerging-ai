"""Build both Role A chunk sets from PDFs in ``document/``.

Examples:
    uv run python scripts/process_pdfs.py
    uv run python scripts/process_pdfs.py --input document --strategy fixed_size
    uv run python scripts/process_pdfs.py --input document/23_25.pdf --strategy both
"""

from __future__ import annotations

import argparse
import json
import logging
import sys
from collections.abc import Sequence
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from pdf_processing import (  # noqa: E402
    ChunkConfig,
    create_fixed_chunks,
    create_section_chunks,
    extract_pdf,
    load_tokenizer,
    write_jsonl,
)

logger = logging.getLogger("process_pdfs")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Extract HTW PDFs and write BGE-M3-tokenized chunks."
    )
    parser.add_argument("--input", default="document", help="PDF file or folder (default: document/)")
    parser.add_argument(
        "--strategy",
        choices=("both", "fixed_size", "section_based"),
        default="both",
        help="Chunking strategy to run (default: both)",
    )
    parser.add_argument("--output-dir", default="data/processed")
    parser.add_argument("--registry", default="data/documents.json")
    parser.add_argument("--version", default=None, help="Explicit version override; otherwise use documents.json")
    parser.add_argument("--language", choices=("de", "en"), default=None)
    parser.add_argument("--max-tokens", type=int, default=500)
    parser.add_argument("--overlap-tokens", type=int, default=50)
    parser.add_argument("--tokenizer", default="BAAI/bge-m3")
    parser.add_argument("--no-overwrite", action="store_true")
    parser.add_argument("--verbose", action="store_true")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(levelname)s %(name)s: %(message)s",
    )

    input_path = Path(args.input)
    if not input_path.exists():
        logger.error("Input path does not exist: %s", input_path)
        return 1
    if input_path.is_file():
        if input_path.suffix.lower() != ".pdf":
            logger.error("Input file is not a PDF: %s", input_path)
            return 1
        pdfs = [input_path]
    elif input_path.is_dir():
        all_pdfs = sorted(input_path.glob("*.pdf"))
        pdfs = [path for path in all_pdfs if "(1)" not in path.stem]
        skipped = len(all_pdfs) - len(pdfs)
        if skipped:
            logger.info("Skipped %d duplicate '(1)' PDF file(s)", skipped)
    else:
        logger.error("Input must be a PDF file or directory: %s", input_path)
        return 1

    if not pdfs:
        logger.error("No PDF files found in %s", input_path)
        return 1

    try:
        config = ChunkConfig(
            max_tokens=args.max_tokens,
            overlap_tokens=args.overlap_tokens,
            tokenizer_name=args.tokenizer,
        )
        tokenizer = load_tokenizer(config)
    except (ValueError, RuntimeError) as exc:
        logger.error("Tokenizer configuration error: %s", exc)
        return 1

    fixed_records: list[dict] = []
    section_records: list[dict] = []
    summary: dict = {
        "tokenizer": config.tokenizer_name,
        "max_tokens": config.max_tokens,
        "overlap_tokens": config.overlap_tokens,
        "documents": [],
        "failed_documents": [],
    }

    for pdf_path in pdfs:
        try:
            document = extract_pdf(
                pdf_path,
                registry_path=args.registry,
                version=args.version,
                language=args.language,
            )
            document_summary = {
                "doc": document.doc,
                "document_name": document.document_name,
                "version": document.version,
                "lang": document.lang,
                "page_count": len(document.pages),
                "empty_pages": [
                    page.page_number for page in document.pages
                    if page.extraction_status == "empty"
                ],
                "page_errors": [
                    page.warning for page in document.pages
                    if page.extraction_status == "error"
                ],
                "warnings": document.warnings,
            }
            if args.strategy in ("both", "fixed_size"):
                chunks = create_fixed_chunks(document, config, tokenizer)
                fixed_records.extend(chunks)
                document_summary["fixed_size_chunks"] = len(chunks)
            if args.strategy in ("both", "section_based"):
                chunks = create_section_chunks(document, config, tokenizer)
                section_records.extend(chunks)
                document_summary["section_based_chunks"] = len(chunks)
            summary["documents"].append(document_summary)
            logger.info("Processed %s (%d pages)", pdf_path.name, len(document.pages))
        except Exception as exc:
            logger.exception("Failed to process %s: %s", pdf_path, exc)
            summary["failed_documents"].append({"file": pdf_path.name, "error": str(exc)})

    output_dir = Path(args.output_dir)
    try:
        if args.strategy in ("both", "fixed_size"):
            target = write_jsonl(
                fixed_records,
                output_dir / "chunks_fixed.jsonl",
                overwrite=not args.no_overwrite,
            )
            logger.info("Wrote %d fixed-size chunks to %s", len(fixed_records), target)
        if args.strategy in ("both", "section_based"):
            target = write_jsonl(
                section_records,
                output_dir / "chunks_section.jsonl",
                overwrite=not args.no_overwrite,
            )
            logger.info("Wrote %d section-based chunks to %s", len(section_records), target)
        summary_path = output_dir / "processing_summary.json"
        if summary_path.exists() and args.no_overwrite:
            raise FileExistsError(f"Output already exists: {summary_path}")
        output_dir.mkdir(parents=True, exist_ok=True)
        summary_path.write_text(
            json.dumps(summary, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        logger.info("Wrote processing summary to %s", summary_path)
    except (OSError, ValueError, FileExistsError) as exc:
        logger.error("Could not write output: %s", exc)
        return 1

    return 1 if summary["failed_documents"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
