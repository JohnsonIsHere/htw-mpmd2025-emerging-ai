"""Page-aware PDF extraction and conservative text cleaning."""

from __future__ import annotations

import json
import logging
import re
import unicodedata
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import fitz

logger = logging.getLogger(__name__)


class PDFProcessingError(RuntimeError):
    """Raised when a PDF cannot be read or processed safely."""


@dataclass(slots=True)
class TextBlock:
    """A paragraph-like text block with its physical source page and layout."""

    text: str
    page_number: int
    bbox: tuple[float, float, float, float]
    font_size: float = 0.0
    is_bold: bool = False


@dataclass(slots=True)
class PDFPage:
    """Extracted content for one physical PDF page; empty pages are retained."""

    page_number: int
    text: str
    blocks: list[TextBlock] = field(default_factory=list)
    height: float = 0.0
    extraction_status: str = "success"
    warning: str = ""


@dataclass(slots=True)
class PDFDocument:
    """A PDF plus the team registry metadata and page-level extracted content."""

    path: Path
    document_name: str
    doc: str
    version: str
    lang: str
    pages: list[PDFPage]
    warnings: list[str] = field(default_factory=list)


def clean_text(text: str) -> str:
    """Normalize PDF text without removing meaningful numbers or symbols."""

    text = unicodedata.normalize("NFC", text).replace("\ufeff", "").replace("\u00ad", "")
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    # Join words split by a line-ending hyphen (for example, ``Prü-\nfung``).
    text = re.sub(
        r"(?<=[A-Za-zÄÖÜäöüß])-\s*\n\s*(?=[A-Za-zÄÖÜäöüß])",
        "",
        text,
    )
    # Some bulletin PDFs glue a sentence number to the first word (``1Macht``).
    text = re.sub(r"(?<![\w§])(\d{1,2})(?=[A-ZÄÖÜ][a-zäöüß])", r"\1 ", text)
    # A line break inside a single PDF text block is normally visual wrapping.
    text = re.sub(r"[ \t]*\n[ \t]*", " ", text)
    text = re.sub(r"[ \t]{2,}", " ", text)
    return text.strip()


def _registry_entry(doc_id: str, registry_path: str | Path | None) -> dict[str, Any]:
    """Read an exact document entry from data/documents.json, if available."""

    if registry_path is None:
        return {}
    path = Path(registry_path)
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        logger.warning("Could not read document registry %s: %s", path, exc)
        return {}
    for entry in data.get("documents", []):
        if entry.get("doc") == doc_id:
            return entry
    return {}


def _extract_blocks(page: fitz.Page, page_number: int) -> list[TextBlock]:
    """Extract text blocks and retain basic font/layout signals for headings."""

    result: list[TextBlock] = []
    page_dict = page.get_text("dict", sort=True)
    for raw_block in page_dict.get("blocks", []):
        if raw_block.get("type", 0) != 0:
            continue
        lines: list[str] = []
        font_sizes: list[float] = []
        is_bold = False
        for line in raw_block.get("lines", []):
            spans = line.get("spans", [])
            line_text = "".join(span.get("text", "") for span in spans)
            if line_text.strip():
                lines.append(line_text)
            for span in spans:
                size = float(span.get("size", 0.0) or 0.0)
                if size:
                    font_sizes.append(size)
                font_name = str(span.get("font", "")).lower()
                flags = int(span.get("flags", 0) or 0)
                is_bold = is_bold or bool(flags & 16) or "bold" in font_name
        text = clean_text("\n".join(lines))
        if not text:
            continue
        bbox_raw = raw_block.get("bbox", (0, 0, 0, 0))
        bbox = tuple(float(value) for value in bbox_raw)
        result.append(
            TextBlock(
                text=text,
                page_number=page_number,
                bbox=bbox,  # type: ignore[arg-type]
                font_size=max(font_sizes, default=0.0),
                is_bold=is_bold,
            )
        )
    return result


def _remove_repeated_margin_blocks(
    pages: list[PDFPage], fraction: float = 0.6
) -> None:
    """Remove exact repeated blocks found only in the top/bottom page margins."""

    if len(pages) < 2:
        return
    occurrences: Counter[str] = Counter()
    for page in pages:
        seen_on_page: set[str] = set()
        for block in page.blocks:
            y0, y1 = block.bbox[1], block.bbox[3]
            in_margin = page.height > 0 and (
                y0 <= page.height * 0.10 or y1 >= page.height * 0.90
            )
            normalized = re.sub(r"\s+", " ", block.text).strip().casefold()
            if in_margin and normalized:
                seen_on_page.add(normalized)
        occurrences.update(seen_on_page)

    threshold = max(2, int(len(pages) * fraction + 0.999))
    repeated = {text for text, count in occurrences.items() if count >= threshold}
    if not repeated:
        return

    for page in pages:
        kept: list[TextBlock] = []
        for block in page.blocks:
            y0, y1 = block.bbox[1], block.bbox[3]
            in_margin = page.height > 0 and (
                y0 <= page.height * 0.10 or y1 >= page.height * 0.90
            )
            normalized = re.sub(r"\s+", " ", block.text).strip().casefold()
            if in_margin and normalized in repeated:
                continue
            kept.append(block)
        page.blocks = kept
        page.text = "\n\n".join(block.text for block in kept)
        if not page.text.strip():
            page.extraction_status = "empty"


def extract_pdf(
    pdf_path: str | Path,
    *,
    registry_path: str | Path | None = "data/documents.json",
    version: str | None = None,
    language: str | None = None,
    remove_repeated_headers_footers: bool = True,
) -> PDFDocument:
    """Extract a PDF page by page, preserving physical one-based page numbers.

    ``version`` takes precedence when explicitly supplied. Otherwise the exact
    document entry in ``documents.json`` is used. Unknown versions stay empty;
    they are never guessed from a filename or PDF metadata.
    """

    path = Path(pdf_path)
    if not path.exists():
        raise FileNotFoundError(f"PDF file does not exist: {path}")
    if not path.is_file():
        raise PDFProcessingError(f"PDF path is not a file: {path}")
    if path.stat().st_size == 0:
        raise PDFProcessingError(f"PDF file is empty: {path}")

    try:
        pdf = fitz.open(path)
    except (fitz.FileDataError, RuntimeError, ValueError) as exc:
        raise PDFProcessingError(f"Cannot open PDF {path}: {exc}") from exc

    pages: list[PDFPage] = []
    warnings: list[str] = []
    try:
        if pdf.needs_pass:
            raise PDFProcessingError(f"PDF is password-protected: {path}")
        if pdf.page_count == 0:
            raise PDFProcessingError(f"PDF contains no pages: {path}")

        for index in range(pdf.page_count):
            page_number = index + 1
            try:
                page = pdf.load_page(index)
                blocks = _extract_blocks(page, page_number)
                page_text = "\n\n".join(block.text for block in blocks)
                pages.append(
                    PDFPage(
                        page_number=page_number,
                        text=page_text,
                        blocks=blocks,
                        height=float(page.rect.height),
                        extraction_status="success" if page_text else "empty",
                    )
                )
            except Exception as exc:  # Keep the page slot rather than shifting later page numbers.
                message = f"Page {page_number}: extraction failed: {exc}"
                logger.warning("%s (%s)", message, path)
                warnings.append(message)
                pages.append(
                    PDFPage(
                        page_number=page_number,
                        text="",
                        extraction_status="error",
                        warning=message,
                    )
                )

        if remove_repeated_headers_footers:
            _remove_repeated_margin_blocks(pages)

        entry = _registry_entry(path.stem, registry_path)
        resolved_version = version if version is not None else entry.get("version", "")
        resolved_language = language if language is not None else entry.get("lang", "")
        # The project handover specifies an empty string for unknown versions.
        resolved_version = str(resolved_version) if resolved_version is not None else ""
        resolved_language = str(resolved_language) if resolved_language is not None else ""

        return PDFDocument(
            path=path,
            document_name=path.name,
            doc=path.stem,
            version=resolved_version,
            lang=resolved_language,
            pages=pages,
            warnings=warnings,
        )
    finally:
        pdf.close()
