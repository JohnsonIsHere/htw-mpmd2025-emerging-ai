"""Tests for Role A PDF extraction and chunking (no network/tokenizer downloads)."""

from __future__ import annotations

import json
import re
from pathlib import Path

import fitz
import pytest

from pdf_processing import (
    ChunkConfig,
    PDFDocument,
    PDFPage,
    PDFProcessingError,
    TextBlock,
    clean_text,
    create_fixed_chunks,
    create_section_chunks,
    extract_pdf,
    validate_unique_chunk_ids,
    write_jsonl,
)


class WhitespaceTokenizer:
    """Small offset-capable tokenizer fixture; production uses BGE-M3."""

    is_fast = True

    def __call__(self, text, **kwargs):
        matches = list(re.finditer(r"\S+", text))
        return {
            "input_ids": list(range(len(matches))),
            "offset_mapping": [(match.start(), match.end()) for match in matches],
        }


def make_pdf(path: Path, page_texts: list[str]) -> Path:
    pdf = fitz.open()
    for page_text in page_texts:
        page = pdf.new_page()
        y = 60
        for paragraph in page_text.split("\n\n"):
            if paragraph:
                page.insert_text((55, y), paragraph, fontsize=11)
            y += 30
    pdf.save(path)
    pdf.close()
    return path


def test_successful_extraction_preserves_physical_page_numbers_and_registry(tmp_path):
    pdf_path = make_pdf(tmp_path / "15_25.pdf", ["First page text", "Second page text"])
    registry = tmp_path / "documents.json"
    registry.write_text(
        json.dumps({"documents": [{"doc": "15_25", "version": "2024", "lang": "de"}]}),
        encoding="utf-8",
    )

    document = extract_pdf(pdf_path, registry_path=registry)

    assert document.doc == "15_25"
    assert document.document_name == "15_25.pdf"
    assert document.version == "2024"
    assert document.lang == "de"
    assert [page.page_number for page in document.pages] == [1, 2]
    assert "First page" in document.pages[0].text
    assert "Second page" in document.pages[1].text


def test_explicit_version_overrides_registry_and_unknown_version_stays_empty(tmp_path):
    pdf_path = make_pdf(tmp_path / "unknown.pdf", ["A paragraph."])
    registry = tmp_path / "documents.json"
    registry.write_text(
        json.dumps({"documents": [{"doc": "unknown", "version": "2024"}]}),
        encoding="utf-8",
    )
    assert extract_pdf(pdf_path, registry_path=registry, version="2025").version == "2025"
    assert extract_pdf(pdf_path, registry_path=tmp_path / "missing.json").version == ""


def test_empty_page_is_retained(tmp_path):
    pdf_path = make_pdf(tmp_path / "empty-page.pdf", ["Text", ""])
    document = extract_pdf(pdf_path)
    assert len(document.pages) == 2
    assert document.pages[1].extraction_status == "empty"
    assert document.pages[1].page_number == 2


def test_empty_pdf_is_reported(tmp_path):
    pdf_path = tmp_path / "empty.pdf"
    pdf_path.write_bytes(b"")
    with pytest.raises(PDFProcessingError, match="PDF file is empty"):
        extract_pdf(pdf_path)


def test_corrupted_pdf_is_reported(tmp_path):
    pdf_path = tmp_path / "broken.pdf"
    pdf_path.write_bytes(b"not a PDF")
    with pytest.raises(PDFProcessingError, match="Cannot open PDF"):
        extract_pdf(pdf_path)


def test_missing_pdf_is_reported(tmp_path):
    with pytest.raises(FileNotFoundError, match="does not exist"):
        extract_pdf(tmp_path / "missing.pdf")


def test_password_protected_pdf_is_reported(tmp_path):
    pdf_path = tmp_path / "protected.pdf"
    pdf = fitz.open()
    pdf.new_page()
    pdf.save(pdf_path, encryption=fitz.PDF_ENCRYPT_AES_256, owner_pw="owner", user_pw="secret")
    pdf.close()
    with pytest.raises(PDFProcessingError, match="password-protected"):
        extract_pdf(pdf_path)


def test_cleaning_joins_hyphenation_and_preserves_legal_symbols():
    raw = "Prü-\nfung besteht\n\n§ 18 (3) Regelung"
    assert clean_text(raw) == "Prüfung besteht § 18 (3) Regelung"
    assert "§ 18" in clean_text("§ 18 (3) Regelung")


def test_cleaning_separates_glued_sentence_number():
    assert clean_text("1Macht der Ausschuss") == "1 Macht der Ausschuss"


def test_repeated_headers_and_footers_are_removed_conservatively(tmp_path):
    pdf = fitz.open()
    for index in range(3):
        page = pdf.new_page()
        page.insert_text((55, 20), "HTW Berlin – Amtliches Mitteilungsblatt", fontsize=8)
        page.insert_text((55, 100), f"Body paragraph on page {index + 1}.", fontsize=11)
        page.insert_text((55, 820), "Footer text", fontsize=8)
    path = tmp_path / "headers.pdf"
    pdf.save(path)
    pdf.close()

    document = extract_pdf(path, remove_repeated_headers_footers=True)

    assert all("HTW Berlin" not in page.text for page in document.pages)
    assert all("Footer text" not in page.text for page in document.pages)
    assert all("Body paragraph" in page.text for page in document.pages)


def make_document(pages: list[PDFPage], name: str = "test.pdf") -> PDFDocument:
    path = Path(name)
    return PDFDocument(
        path=path,
        document_name=path.name,
        doc=path.stem,
        version="",
        lang="de",
        pages=pages,
    )


def block(text: str, page: int, *, bold: bool = False, size: float = 11) -> TextBlock:
    return TextBlock(text=text, page_number=page, bbox=(50, 60, 500, 90), font_size=size, is_bold=bold)


def test_fixed_chunking_uses_configured_token_limit_and_overlap_without_text_loss():
    source_text = " ".join(f"word{i}" for i in range(1, 26))
    document = make_document([PDFPage(1, source_text, [block(source_text, 1)])])
    chunks = create_fixed_chunks(
        document,
        ChunkConfig(max_tokens=10, overlap_tokens=2),
        WhitespaceTokenizer(),
    )

    assert len(chunks) == 3
    assert all(chunk["token_count"] <= 10 for chunk in chunks)
    assert chunks[0]["text"].split()[-2:] == chunks[1]["text"].split()[:2]
    assert chunks[1]["text"].split()[-2:] == chunks[2]["text"].split()[:2]
    covered = {word for chunk in chunks for word in chunk["text"].split()}
    assert set(source_text.split()).issubset(covered)
    assert all(chunk["chunking_method"] == "fixed_size" for chunk in chunks)


def test_fixed_chunk_can_span_pages_and_records_all_source_pages():
    page_one = " ".join(f"alpha{i}" for i in range(1, 9))
    page_two = " ".join(f"beta{i}" for i in range(1, 9))
    document = make_document([
        PDFPage(1, page_one, [block(page_one, 1)]),
        PDFPage(2, page_two, [block(page_two, 2)]),
    ])
    chunks = create_fixed_chunks(
        document,
        ChunkConfig(max_tokens=10, overlap_tokens=2),
        WhitespaceTokenizer(),
    )
    spanning = next(chunk for chunk in chunks if chunk["pages"] == [1, 2])
    assert spanning["page"] == 1
    assert spanning["page_start"] == 1
    assert spanning["page_end"] == 2


def test_section_chunking_preserves_heading_hierarchy_and_context():
    heading = block("§ 1 General rules", 1, bold=True, size=16)
    paragraph_one = block("Students must complete all required modules.", 1)
    subheading = block("1.1 Examination requirements", 1, bold=True, size=14)
    paragraph_two = block("Students must pass the final examination.", 2)
    document = make_document([
        PDFPage(1, "", [heading, paragraph_one, subheading]),
        PDFPage(2, "", [paragraph_two]),
    ])

    chunks = create_section_chunks(
        document,
        ChunkConfig(max_tokens=30, overlap_tokens=5),
        WhitespaceTokenizer(),
    )

    assert len(chunks) == 2
    assert chunks[0]["heading_path"] == ["§ 1 General rules"]
    assert chunks[1]["heading_path"] == ["§ 1 General rules", "1.1 Examination requirements"]
    assert "§ 1 General rules" in chunks[1]["text"]
    assert "1.1 Examination requirements" in chunks[1]["text"]
    assert chunks[1]["page"] == 2
    assert chunks[1]["pages"] == [1, 2]


def test_numbered_sibling_headings_do_not_inherit_previous_sibling():
    root = block("§ 4 Programme", 1, bold=True, size=16)
    parent = block("1 General provisions", 1, bold=True, size=15)
    first_heading = block("1.1 First subsection", 1, bold=True, size=14)
    first_body = block("First subsection content.", 1)
    second_heading = block("1.2 Second subsection", 2, bold=True, size=14)
    second_body = block("Second subsection content.", 2)
    document = make_document([
        PDFPage(1, "", [root, parent, first_heading, first_body]),
        PDFPage(2, "", [second_heading, second_body]),
    ])

    chunks = create_section_chunks(
        document,
        ChunkConfig(max_tokens=40, overlap_tokens=5),
        WhitespaceTokenizer(),
    )

    second = next(chunk for chunk in chunks if "Second subsection content" in chunk["text"])
    assert second["heading_path"] == ["§ 4 Programme", "1 General provisions", "1.2 Second subsection"]
    assert "1.1 First subsection" not in second["text"]


def test_section_chunking_splits_oversized_paragraph_and_keeps_overlap():
    heading = block("§ 2 Details", 1, bold=True, size=16)
    long_paragraph = block(" ".join(f"detail{i}" for i in range(31)), 1)
    document = make_document([PDFPage(1, "", [heading, long_paragraph])])
    chunks = create_section_chunks(
        document,
        ChunkConfig(max_tokens=10, overlap_tokens=2),
        WhitespaceTokenizer(),
    )

    assert len(chunks) > 1
    assert all(chunk["token_count"] <= 10 for chunk in chunks)
    assert all("§ 2 Details" in chunk["text"] for chunk in chunks)
    first_body = chunks[0]["text"].split("§ 2 Details", 1)[1].split()
    second_body = chunks[1]["text"].split("§ 2 Details", 1)[1].split()
    assert first_body[-2:] == second_body[:2]
    all_body_tokens = " ".join(chunk["text"] for chunk in chunks)
    assert all(f"detail{i}" in all_body_tokens for i in range(31))


def test_section_chunking_keeps_paragraphs_together_when_they_fit():
    heading = block("§ 3 Study", 1, bold=True, size=16)
    first = block("First related paragraph.", 1)
    second = block("Second related paragraph.", 1)
    document = make_document([PDFPage(1, "", [heading, first, second])])
    chunks = create_section_chunks(
        document,
        ChunkConfig(max_tokens=30, overlap_tokens=5),
        WhitespaceTokenizer(),
    )
    assert len(chunks) == 1
    assert "First related paragraph." in chunks[0]["text"]
    assert "Second related paragraph." in chunks[0]["text"]


def test_missing_version_is_not_fabricated_in_chunk_metadata():
    passage = "A short source passage."
    document = make_document([PDFPage(4, passage, [block(passage, 4)])], "unknown.pdf")
    chunk = create_fixed_chunks(
        document,
        ChunkConfig(max_tokens=20, overlap_tokens=2),
        WhitespaceTokenizer(),
    )[0]
    assert chunk["version"] == ""
    assert chunk["page"] == 4
    assert chunk["pages"] == [4]


def test_jsonl_serialization_is_utf8_and_one_record_per_line(tmp_path):
    passage = "Prüfungsordnung – § 18"
    document = make_document([PDFPage(1, passage, [block(passage, 1)])], "reg.pdf")
    chunks = create_fixed_chunks(
        document,
        ChunkConfig(max_tokens=30, overlap_tokens=2),
        WhitespaceTokenizer(),
    )
    output = write_jsonl(chunks, tmp_path / "nested" / "chunks.jsonl")
    lines = output.read_text(encoding="utf-8").splitlines()
    assert len(lines) == 1
    record = json.loads(lines[0])
    assert record["text"] == passage
    assert record["version"] == ""
    assert record["pages"] == [1]
    assert "Prüfungsordnung" in lines[0]


def test_duplicate_chunk_ids_are_rejected():
    passage = "Same source passage."
    document = make_document([PDFPage(1, passage, [block(passage, 1)])])
    chunk = create_fixed_chunks(
        document,
        ChunkConfig(max_tokens=20, overlap_tokens=2),
        WhitespaceTokenizer(),
    )[0]
    with pytest.raises(ValueError, match="Duplicate chunk IDs"):
        validate_unique_chunk_ids([chunk, chunk])


def test_chunk_config_validates_chunk_size_and_overlap():
    with pytest.raises(ValueError, match="smaller than max_tokens"):
        ChunkConfig(max_tokens=50, overlap_tokens=50)


def test_jsonl_writer_refuses_non_jsonl_extension_and_existing_file_when_requested(tmp_path):
    with pytest.raises(ValueError, match="end in .jsonl"):
        write_jsonl([], tmp_path / "chunks.json")
    output = write_jsonl([], tmp_path / "chunks.jsonl")
    with pytest.raises(FileExistsError, match="already exists"):
        write_jsonl([], output, overwrite=False)
