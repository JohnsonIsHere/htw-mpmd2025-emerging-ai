"""BGE-M3-token-aware fixed-size and section-based PDF chunking."""

from __future__ import annotations

import json
import os
import re
import tempfile
from collections import defaultdict
from pathlib import Path
from typing import Any, Iterable, Sequence

from .config import ChunkConfig, load_tokenizer
from .pdf_loader import PDFDocument, PDFPage, TextBlock

# Legal section headings and common numbered subsection headings.
_SECTION_HEADING = re.compile(r"^\s*§+\s*\d+[A-Za-z]?(?:\s|$)", re.IGNORECASE)
_ARTICLE_HEADING = re.compile(r"^\s*(?:Artikel|Article|Art\.)\s+\d+\b", re.IGNORECASE)
_NUMBERED_HEADING = re.compile(r"^\s*(\d+(?:\.\d+){0,3})\.?\s+\S+")
_APPENDIX_HEADING = re.compile(r"^\s*(?:Anlage|Appendix|Annex)\b", re.IGNORECASE)


def _token_offsets(text: str, tokenizer: Any) -> list[tuple[int, int]]:
    """Return non-empty character offsets for the supplied tokenizer tokens."""

    if not text:
        return []
    encoded = tokenizer(
        text,
        add_special_tokens=False,
        return_offsets_mapping=True,
        truncation=False,
    )
    offsets = encoded.get("offset_mapping")
    if offsets is None:
        raise ValueError(
            "The tokenizer must provide offset_mapping. Use the fast BGE-M3 tokenizer."
        )
    # Some tokenizer wrappers add a batch dimension; normalize a single input.
    if offsets and isinstance(offsets[0], list) and offsets[0] and isinstance(offsets[0][0], (list, tuple)):
        offsets = offsets[0]
    return [(int(start), int(end)) for start, end in offsets if int(end) > int(start)]


def _token_count(text: str, tokenizer: Any) -> int:
    return len(_token_offsets(text, tokenizer))


def _flatten_document(document: PDFDocument) -> tuple[str, list[tuple[int, int, TextBlock]]]:
    """Join text blocks in reading order and record each block's character span."""

    pieces: list[str] = []
    spans: list[tuple[int, int, TextBlock]] = []
    position = 0
    for page in document.pages:
        for block in page.blocks:
            if not block.text.strip():
                continue
            if pieces:
                pieces.append("\n\n")
                position += 2
            start = position
            pieces.append(block.text)
            position += len(block.text)
            spans.append((start, position, block))
    return "".join(pieces), spans


def _pages_for_span(
    start: int,
    end: int,
    spans: Sequence[tuple[int, int, TextBlock]],
) -> list[int]:
    pages = {
        block.page_number
        for block_start, block_end, block in spans
        if block_start < end and block_end > start
    }
    return sorted(pages)


def _new_record(
    document: PDFDocument,
    *,
    text: str,
    body_pages: Sequence[int],
    context_pages: Sequence[int],
    heading_path: Sequence[str],
    chunking_method: str,
    chunk_index: int,
    token_count: int,
    page_counters: dict[int, int],
) -> dict[str, Any]:
    body_pages = sorted(set(body_pages))
    if not body_pages:
        raise ValueError("A chunk must have at least one source page containing body text")
    first_body_page = body_pages[0]
    page_counters[first_body_page] += 1
    chunk_id = f"{document.doc}_p{first_body_page:03d}_{page_counters[first_body_page]:02d}"
    all_pages = sorted(set(body_pages) | set(context_pages))
    section = " > ".join(heading_path)

    # Keep every field required by docs/HANDOVERS.md; extra fields are additive.
    return {
        "chunk_id": chunk_id,
        "doc": document.doc,
        "version": document.version,
        "page": first_body_page,
        "section": section,
        "lang": document.lang,
        "text": text.strip(),
        "document_name": document.document_name,
        "pages": all_pages,
        "page_start": body_pages[0],
        "page_end": body_pages[-1],
        "chunking_method": chunking_method,
        "chunk_index": chunk_index,
        "token_count": token_count,
        "heading_path": list(heading_path),
    }


def create_fixed_chunks(
    document: PDFDocument,
    config: ChunkConfig | None = None,
    tokenizer: Any | None = None,
) -> list[dict[str, Any]]:
    """Create overlapping windows of BGE-M3 tokens across the complete PDF."""

    settings = config or ChunkConfig()
    token_counter = tokenizer if tokenizer is not None else load_tokenizer(settings)
    full_text, spans = _flatten_document(document)
    offsets = _token_offsets(full_text, token_counter)
    if not offsets:
        return []

    # Resolve the heading context at the start of each block for useful metadata.
    block_heading_paths = _detect_heading_paths(document)
    block_path_by_id = {id(block): path for block, path, _ in block_heading_paths}

    stride = settings.max_tokens - settings.overlap_tokens
    records: list[dict[str, Any]] = []
    page_counters: dict[int, int] = defaultdict(int)
    chunk_index = 0

    for token_start in range(0, len(offsets), stride):
        token_end = min(token_start + settings.max_tokens, len(offsets))
        char_start = offsets[token_start][0]
        char_end = offsets[token_end - 1][1]
        body_text = full_text[char_start:char_end].strip()
        body_pages = _pages_for_span(char_start, char_end, spans)
        if not body_text or not body_pages:
            continue
        first_block = next(
            (
                block
                for block_start, block_end, block in spans
                if block_start < char_end and block_end > char_start
            ),
            None,
        )
        heading_path = block_path_by_id.get(id(first_block), ()) if first_block else ()
        chunk_index += 1
        records.append(
            _new_record(
                document,
                text=body_text,
                body_pages=body_pages,
                context_pages=[],
                heading_path=heading_path,
                chunking_method="fixed_size",
                chunk_index=chunk_index,
                token_count=token_end - token_start,
                page_counters=page_counters,
            )
        )
        if token_end == len(offsets):
            break
    return records


def _median_page_font_size(page: PDFPage) -> float:
    values = [block.font_size for block in page.blocks if block.font_size > 0]
    if not values:
        return 0.0
    values.sort()
    return values[len(values) // 2]


def _heading_info(
    block: TextBlock, median_font: float
) -> tuple[str, tuple[int, ...] | None] | None:
    """Classify likely headings and return their type/numbering hierarchy."""

    text = block.text.strip()
    if not text or len(text) > 200:
        return None
    if _SECTION_HEADING.match(text) or _ARTICLE_HEADING.match(text) or _APPENDIX_HEADING.match(text):
        return "root", None

    numbered = _NUMBERED_HEADING.match(text)
    styled = block.is_bold or (
        median_font > 0 and block.font_size >= median_font * 1.12
    )
    if numbered and (styled or numbered.group(1).count(".") >= 1):
        number_path = tuple(int(part) for part in numbered.group(1).split("."))
        return "number", number_path
    if styled:
        return "generic", None
    return None


def _detect_heading_paths(
    document: PDFDocument,
) -> list[tuple[TextBlock, tuple[str, ...], tuple[int, ...]]]:
    """Attach best-effort heading context and its source pages to each block.

    Numbered siblings such as ``1.1`` and ``1.2`` share the same numbered
    parent (``1``) when that heading exists. If a parent heading is absent,
    the numbered headings remain children of the nearest section root.
    """

    # Stack entries: kind, optional numeric path, heading text, source page.
    stack: list[tuple[str, tuple[int, ...] | None, str, int]] = []
    result: list[tuple[TextBlock, tuple[str, ...], tuple[int, ...]]] = []
    for page in document.pages:
        median_font = _median_page_font_size(page)
        for block in page.blocks:
            info = _heading_info(block, median_font)
            if info is not None:
                kind, number_path = info
                if kind == "root":
                    stack = [(kind, None, block.text.strip(), block.page_number)]
                elif kind == "number":
                    parents = [
                        entry
                        for entry in stack
                        if entry[0] == "root"
                        or (
                            entry[0] == "number"
                            and entry[1] is not None
                            and len(entry[1]) < len(number_path or ())
                            and (number_path or ())[: len(entry[1])] == entry[1]
                        )
                    ]
                    stack = parents + [(kind, number_path, block.text.strip(), block.page_number)]
                else:  # bold/larger unnumbered subheading
                    roots = [entry for entry in stack if entry[0] == "root"]
                    numeric_parent = next(
                        (entry for entry in reversed(stack) if entry[0] == "number"),
                        None,
                    )
                    stack = roots + ([numeric_parent] if numeric_parent else [])
                    if not stack and block.text.strip():
                        stack = []
                    stack.append((kind, None, block.text.strip(), block.page_number))

            result.append(
                (
                    block,
                    tuple(entry[2] for entry in stack),
                    tuple(dict.fromkeys(entry[3] for entry in stack)),
                )
            )
    return result


def _slice_token_window(text: str, offsets: Sequence[tuple[int, int]], start: int, end: int) -> str:
    if start >= end:
        return ""
    return text[offsets[start][0] : offsets[end - 1][1]].strip()


def _split_oversized_paragraph(
    paragraph: str,
    heading_text: str,
    config: ChunkConfig,
    tokenizer: Any,
) -> list[tuple[str, int]]:
    """Split one paragraph at token boundaries, retaining configured overlap."""

    offsets = _token_offsets(paragraph, tokenizer)
    if not offsets:
        return []
    prefix = f"{heading_text}\n\n" if heading_text else ""
    prefix_tokens = _token_count(prefix.rstrip(), tokenizer) if prefix else 0
    body_limit = config.max_tokens - prefix_tokens
    if body_limit < 1:
        # In an unusual long-heading case retain the leaf heading only.
        leaf = heading_text.splitlines()[-1] if heading_text else ""
        prefix = f"{leaf}\n\n" if leaf else ""
        prefix_tokens = _token_count(prefix.rstrip(), tokenizer) if prefix else 0
        body_limit = config.max_tokens - prefix_tokens
    if body_limit < 1:
        prefix = ""
        body_limit = config.max_tokens

    results: list[tuple[str, int]] = []
    token_start = 0
    while token_start < len(offsets):
        token_end = min(token_start + body_limit, len(offsets))
        while token_end > token_start:
            body = _slice_token_window(paragraph, offsets, token_start, token_end)
            combined = f"{prefix}{body}".strip()
            if _token_count(combined, tokenizer) <= config.max_tokens:
                break
            token_end -= 1
        if token_end <= token_start:
            raise ValueError("Could not fit a token into the configured chunk size")
        body = _slice_token_window(paragraph, offsets, token_start, token_end)
        combined = f"{prefix}{body}".strip()
        results.append((combined, _token_count(combined, tokenizer)))
        if token_end == len(offsets):
            break
        token_start = max(token_start + 1, token_end - config.overlap_tokens)
    return results


def create_section_chunks(
    document: PDFDocument,
    config: ChunkConfig | None = None,
    tokenizer: Any | None = None,
) -> list[dict[str, Any]]:
    """Group related paragraph blocks by detected headings and split long parts.

    Heading recognition is heuristic: numbered legal headings and bold/larger
    text are treated as structure, while ordinary numbered paragraphs remain
    body text. PDFs with poor font/layout extraction may have incomplete paths.
    """

    settings = config or ChunkConfig()
    token_counter = tokenizer if tokenizer is not None else load_tokenizer(settings)
    annotated = _detect_heading_paths(document)

    groups: list[dict[str, Any]] = []
    for block, path, path_pages in annotated:
        if not block.text.strip():
            continue
        key = tuple(path)
        if not groups or groups[-1]["path"] != key:
            groups.append({"path": key, "heading_pages": [], "paragraphs": []})
        for heading_page in path_pages:
            if heading_page not in groups[-1]["heading_pages"]:
                groups[-1]["heading_pages"].append(heading_page)
        if block.text.strip() in key:
            continue
        groups[-1]["paragraphs"].append(block)

    records: list[dict[str, Any]] = []
    page_counters: dict[int, int] = defaultdict(int)
    for group in groups:
        paragraphs: list[TextBlock] = group["paragraphs"]
        if not paragraphs:
            continue
        heading_path: tuple[str, ...] = group["path"]
        heading_text = "\n".join(heading_path)
        heading_prefix = f"{heading_text}\n\n" if heading_text else ""
        heading_tokens = _token_count(heading_text, token_counter) if heading_text else 0
        body_limit = settings.max_tokens - heading_tokens
        if body_limit < 1:
            # Keep the leaf heading where possible; avoid emitting an invalid chunk.
            heading_path = heading_path[-1:]
            heading_text = "\n".join(heading_path)
            heading_prefix = f"{heading_text}\n\n" if heading_text else ""

        current: list[TextBlock] = []

        def emit(items: Sequence[TextBlock], body_text: str, count: int) -> None:
            if not items or not body_text.strip():
                return
            body_pages = sorted({item.page_number for item in items})
            context_pages = list(group["heading_pages"])
            records.append(
                _new_record(
                    document,
                    text=f"{heading_prefix}{body_text}".strip(),
                    body_pages=body_pages,
                    context_pages=context_pages,
                    heading_path=heading_path,
                    chunking_method="section_based",
                    chunk_index=len(records) + 1,
                    token_count=count,
                    page_counters=page_counters,
                )
            )

        def current_body(items: Sequence[TextBlock]) -> str:
            return "\n\n".join(item.text for item in items)

        for paragraph in paragraphs:
            candidate_items = [*current, paragraph]
            candidate_body = current_body(candidate_items)
            candidate_text = f"{heading_prefix}{candidate_body}".strip()
            candidate_count = _token_count(candidate_text, token_counter)
            if candidate_count <= settings.max_tokens:
                current = candidate_items
                continue

            if current:
                body = current_body(current)
                full = f"{heading_prefix}{body}".strip()
                emit(current, body, _token_count(full, token_counter))
                current = []

            paragraph_text = paragraph.text.strip()
            full_single = f"{heading_prefix}{paragraph_text}".strip()
            if _token_count(full_single, token_counter) <= settings.max_tokens:
                current = [paragraph]
                continue

            split_parts = _split_oversized_paragraph(
                paragraph_text, heading_text, settings, token_counter
            )
            # The overlap belongs to the split paragraph text; page provenance stays exact.
            for split_text, count in split_parts:
                records.append(
                    _new_record(
                        document,
                        text=split_text,
                        body_pages=[paragraph.page_number],
                        context_pages=list(group["heading_pages"]),
                        heading_path=heading_path,
                        chunking_method="section_based",
                        chunk_index=len(records) + 1,
                        token_count=count,
                        page_counters=page_counters,
                    )
                )

        if current:
            body = current_body(current)
            full = f"{heading_prefix}{body}".strip()
            emit(current, body, _token_count(full, token_counter))

    return records


def validate_unique_chunk_ids(records: Iterable[dict[str, Any]]) -> None:
    """Raise when two output records share a chunk ID."""

    seen: set[str] = set()
    for record in records:
        chunk_id = str(record.get("chunk_id", ""))
        if not chunk_id:
            raise ValueError("Every chunk must have a non-empty chunk_id")
        if chunk_id in seen:
            raise ValueError(f"Duplicate chunk IDs found: {chunk_id}")
        seen.add(chunk_id)


def write_jsonl(
    records: Sequence[dict[str, Any]],
    output_path: str | Path,
    *,
    overwrite: bool = True,
) -> Path:
    """Write one UTF-8 JSON record per line using an atomic file replacement."""

    path = Path(output_path)
    if path.suffix.lower() != ".jsonl":
        raise ValueError("Chunk output path must end in .jsonl")
    validate_unique_chunk_ids(records)
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists() and not overwrite:
        raise FileExistsError(f"Output already exists: {path}")

    temporary_name: str | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            newline="\n",
            dir=path.parent,
            prefix=f".{path.name}.",
            suffix=".tmp",
            delete=False,
        ) as temporary:
            temporary_name = temporary.name
            for record in records:
                temporary.write(json.dumps(record, ensure_ascii=False) + "\n")
        os.replace(temporary_name, path)
    except Exception:
        if temporary_name and os.path.exists(temporary_name):
            os.unlink(temporary_name)
        raise
    return path
