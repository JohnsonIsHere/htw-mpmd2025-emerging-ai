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
scripts/             command-line runners
runs/<exp>/          saved runs: retrieval.jsonl, answers.jsonl, labels.csv, config.yaml
runs/_example/       example of each run file (see docs/HANDOVERS.md)
business/            cost inputs for the business case (Role E)
logs/<name>.md       personal work logs (template: logs/_template.md)
tests/               unit tests: python3 -m unittest discover tests
```

## Quick start

Everyone uses **Python 3.12** (pinned in `.python-version` and `pyproject.toml`), managed with [uv](https://docs.astral.sh/uv/). Core code is standard library only; `pdftotext` (poppler) is needed for the page fixture.

First download the regulation PDFs from the team Google Drive into `document/` and keep the file names exactly as they are (`23_25.pdf`, `15_25.pdf`, …): chunk ids are built from them. The folder is git-ignored.

```bash
uv sync                                       # creates .venv with Python 3.12
uv run python -m unittest discover tests
uv run python scripts/make_page_chunks.py     # temporary page-level chunks for testing
uv run python scripts/run_answers.py --mode gold --variant V1 --exp demo   # offline mock model
```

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
