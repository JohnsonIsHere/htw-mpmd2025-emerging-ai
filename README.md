# HTW Regulations Assistant

MPMD 3.4 Emerging Technologies and AI, case study, HTW Berlin 2026.

A RAG assistant that answers MPMD students' exam-rule questions (English or German) only from HTW's official regulations, cites document, § and page, and says "not in the documents" when it cannot know. The deliverable is the measurement: accuracy, hallucination rate, refusals and cost per answer on a frozen set of 50 questions.

Project conventions, roles, file formats and evaluation rules: see [`CLAUDE.md`](CLAUDE.md).

## Layout

```
document/            regulation PDFs (sources) and the team question sheet
data/processed/      chunks.jsonl (Role A)
eval/                questions.jsonl (Role D); eval/drafts/ per-person drafts
src/answer/          answer step: prompts, citations, refusals (Role C)
scripts/             command-line runners
runs/<exp>/          saved runs: retrieval.jsonl, answers.jsonl, config.yaml
logs/<name>.md       personal diaries
tests/               unit tests: python3 -m unittest discover tests
```

## Quick start

Python 3.10+, standard library only so far; `pdftotext` (poppler) for the page fixture.

```bash
python3 -m unittest discover tests
python3 scripts/make_page_chunks.py          # temporary page-level chunks for testing
python3 scripts/run_answers.py --mode gold --variant V1 --exp demo   # offline mock model
```

API keys go in a local `.env` file (git-ignored), e.g. `GEMINI_API_KEY=...`.

## Working rules

- Commit your own work under your own git identity.
- Work on a branch, open a pull request, get a named teammate's review before merging to `main`.
- Log every AI tool use in [`AI_USE_LOG.md`](AI_USE_LOG.md) and every source in [`SOURCES.md`](SOURCES.md).

## Team

| Role | Part | Member |
|---|---|---|
| A | Data: PDFs to chunks | |
| B | Search | |
| C | Answers: citations, refusals | Chang Hsuan Yang |
| D | Testing: questions, scoring | |
| E | Business and law | |
