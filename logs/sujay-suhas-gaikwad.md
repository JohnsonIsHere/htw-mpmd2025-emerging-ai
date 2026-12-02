# Work log: Sujay Suhas Gaikwad (Role A · PDF processing and chunking)

## 2026-11-24 — simplified BGE-M3 implementation

**What I changed**
- Added a separate, deliberately small `src/pdf_processing/` package with four files: `__init__.py`, `pdf_loader.py`, `config.py`, and `chunkers.py`.
- Kept the existing `src/answer/` Role C code unchanged.
- Added BGE-M3 fast-tokenizer loading (`BAAI/bge-m3`) without loading embedding-model weights.
- Set the defaults to 500 tokens and 50-token overlap.
- Preserved the team JSONL contract and added page/heading provenance.
- Kept source PDFs in the root-level, git-ignored `document/` folder.

**Verification**
- `pytest -q`: 42 passed, including the existing Role C tests.
- `python -m unittest discover -s tests -v`: 21 passed.
- `python -m compileall -q src/pdf_processing scripts/process_pdfs.py tests/test_pdf_processing.py`: passed.
- Unit tests use a local offset-aware tokenizer fixture, so no external API or Hugging Face download is needed for tests.
- The BGE-M3 tokenizer itself and actual Drive PDFs still need local verification: the PDFs were not included in the repository archive, and this environment did not have `transformers` installed.
- The project pins Python 3.12; this workspace only had Python 3.13.5, so `uv.lock` could not be regenerated here.

**Known limitations**
- Heading detection is heuristic.
- OCR and complex table reconstruction are not included.
- Cover/editorial pages are retained until the team supplies explicit exclusions.
