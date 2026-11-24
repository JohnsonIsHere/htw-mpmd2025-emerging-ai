# HTW Regulations Assistant

MPMD 3.4 Emerging Technologies and AI, case study, HTW Berlin 2026.

A RAG assistant that answers MPMD students' exam-rule questions (English or German) only from HTW's official regulations, cites document, § and page, and says "not in the documents" when it cannot know. The deliverable is the measurement: accuracy, hallucination rate, refusals and cost per answer on a frozen set of 50 questions.

**New here? Start with [`docs/HANDOVERS.md`](docs/HANDOVERS.md)**: how the roles fit together, every file format, with an example file for each.

Project conventions, roles and evaluation rules: see [`CLAUDE.md`](CLAUDE.md).

## Layout

```
docs/HANDOVERS.md    how the roles hand files to each other (start here)
document/            regulation PDFs (sources) and the team question sheet
data/documents.json  list of documents: id, title, language, who it applies to
data/processed/      chunks.jsonl (Role A)
eval/                questions.jsonl (Role D); eval/drafts/ per-person drafts
src/answer/          answer step: prompts, citations, refusals (Role C)
src/pdf_processing/  PDF extraction and chunking (Role A; four small modules)
scripts/             command-line runners
runs/<exp>/          saved runs: retrieval.jsonl, answers.jsonl, labels.csv, config.yaml
runs/_example/       example of each run file (see docs/HANDOVERS.md)
business/            cost inputs for the business case (Role E)
logs/<name>.md       personal work logs (template: logs/_template.md)
tests/               unit tests: python3 -m unittest discover tests
```

## Quick start

Everyone uses **Python 3.12** (pinned in `.python-version` and `pyproject.toml`), managed with [uv](https://docs.astral.sh/uv/).

First download the regulation PDFs from the team Google Drive into `document/` and keep the file names exactly as they are (`23_25.pdf`, `15_25.pdf`, …): document and chunk ids are built from them. The folder is git-ignored.

```bash
uv lock
uv sync --extra dev --extra bge-tokenizer
uv run pytest -q
uv run python scripts/process_pdfs.py --input document --strategy both
uv run python scripts/run_answers.py --mode gold --variant V1 --exp demo
```

The first PDF-processing run loads the **BGE-M3 tokenizer** (`BAAI/bge-m3`) from Hugging Face. It does not load the embedding model weights. Role A uses 500 tokenizer tokens per chunk with 50-token overlap; the same maximum applies to section-based chunks. The tokenizer cache avoids downloading it again on subsequent runs.

Add a package with `uv add <name>` so `pyproject.toml` and `uv.lock` stay in sync, and commit both.

API keys go in a local `.env` file (git-ignored), e.g. `GEMINI_API_KEY=...`.

## Working rules

- Commit your own work under your own git identity.
- Work on a branch, open a pull request, get a named teammate's review before merging to `main`.
- Log every AI tool use in [`AI_USE_LOG.md`](AI_USE_LOG.md) and every source in [`SOURCES.md`](SOURCES.md).

## Team

| Role | Part | Member |
|---|---|---|
| A | Data: PDFs to chunks | Sujay Suhas Gaikwad |
| B | Search | Lakshya Garg |
| C | Answers: citations, refusals | Chang Hsuan Yang |
| D | Testing: questions, scoring | Tales Thury Vieira Hauache |
| E | Business and law | Angela Salapa |


## Role A · PDF processing and chunking

PDFs belong in the root-level, git-ignored `document/` folder. Generated files go
into `data/processed/`: `chunks_fixed.jsonl`, `chunks_section.jsonl`, and
`processing_summary.json`. The team selects one chunking strategy as
`chunks.jsonl` for Role B.

The processor keeps the existing handover fields (`chunk_id`, `doc`, `version`,
`page`, `section`, `lang`, `text`) and adds page/heading provenance fields. Page
numbers are one-based physical PDF pages. Versions come from an explicit CLI
value or the exact entry in `data/documents.json`; unknown versions remain empty.

The package is intentionally limited to four files: `pdf_loader.py` extracts
page-aware text and cleans it, `config.py` holds tokenizer/chunk settings,
`chunkers.py` implements both strategies and JSONL writing, and `__init__.py`
exposes the public API. Defaults are 500 BGE-M3 tokens and 50-token overlap.

```bash
uv run python scripts/process_pdfs.py --input document --strategy both
uv run python scripts/process_pdfs.py --input document/23_25.pdf --strategy section_based
```

Structure detection is heuristic (formatting and heading numbering). Scanned
pages need OCR, which is not included. Complex table reconstruction and unusual
multi-column reading order remain limitations. Cover/editorial pages are not
automatically dropped; apply only explicit, team-agreed page exclusions.
