# HTW Regulations Assistant

MPMD 3.4 Emerging Technologies and AI, case study, HTW Berlin 2026.

A RAG assistant that answers MPMD students' exam-rule questions (English or German) only from HTW's official regulations, cites document, § and page, and says "not in the documents" when it cannot know. The deliverable is the measurement: accuracy, hallucination rate, refusals and cost per answer on a frozen set of 50 questions.

**New here? Start with [`docs/HANDOVERS.md`](docs/HANDOVERS.md)**: how the roles fit together, every file format, with an example file for each.

Project conventions, roles and evaluation rules: see [`CLAUDE.md`](CLAUDE.md).

## Final results (50 frozen questions, gemini-3.1-flash-lite)

Human labels, blind, 5 graders, 450 answers (9 runs × 50). Accuracy = `correct` / 50; hallucination = label `wrong` or cited page does not support the claim ([`eval/LABELLING_GUIDE.md`](eval/LABELLING_GUIDE.md)); penalty +1 correct, 0 partial or refusal, −3 wrong. 95 % Wilson ranges. Cost at €0.2238 / €1.3426 per 1M input / output tokens.

| Run | Passages | Accuracy (95 %) | Hallucination (95 %) | Penalty / question | € per 1,000 answers |
|---|---|---|---|---|---|
| CB | none (closed-book) | 36 % [24–50] | 98 % [90–100] ¹ | −1.08 | 0.08 |
| V1 gold | gold pages | 76 % [63–86] | 4 % [1–13] | +0.70 | 0.60 |
| V1T gold | gold pages | 78 % [65–87] | 2 % [0–10] | +0.72 | 0.65 |
| V2 gold | gold pages | 76 % [63–86] | 6 % [2–16] | +0.70 | 0.68 |
| V1 dense | dense top 5 | 58 % [44–71] | 2 % [0–10] | +0.52 | 0.49 |
| V1T dense | dense top 5 | 58 % [44–71] | 4 % [1–13] | +0.46 | 0.55 |
| V2 dense | dense top 5 | 54 % [40–67] | 4 % [1–13] | +0.42 | 0.57 |
| **V2 dense_rerank** | dense top 15, reranked to 5 | **66 % [52–78]** | **8 % [3–19]** ² | **+0.54** | **0.63** |
| LC | all 270 pages in the prompt | 74 % [60–84] | 8 % [3–19] | +0.68 | 32.17 ³ |

¹ CB cites nothing, so 49 of its 50 answers count as ungrounded; 24/50 (48 %) are factually `wrong`.
² Two of the four are dates taken from V2's "Applies to:" scope line, which is not on the cited page (see the 4 Dec entry in [`logs/chang-hsuan-yang.md`](logs/chang-hsuan-yang.md)); V2 gold has two such cases as well.
³ LC is Role E's run (`runs/e_final50_longcontext_flashlite31`), costed with `scripts/summarize_runs.py` at the same prices; the other costs are in [`business/run_costs_role_c_final50.csv`](business/run_costs_role_c_final50.csv).

- **Grounding works.** V2 dense_rerank vs closed-book: 33 vs 18 correct (p = 0.0015) and 4 vs 49 hallucinations (p < 0.0001), exact McNemar on the same 50 questions.
- **Search vs long context: no significant difference, very different cost.** V2 dense_rerank 66 % vs LC 74 % (p = 0.344) at about 51× lower cost per answer (€0.63 vs €32.17 per 1,000). Reranking (vs V2 dense, p = 0.146) and gold passages (vs dense_rerank, p = 0.125) are also not significant at n = 50.
- **Stated confidence is not calibrated.** V1T states 100 % on every answer: Brier 0.025 (gold) and 0.0645 (dense), each slightly worse than always stating the accuracy (0.0244, 0.0604). The confidence target works as a refusal rule, not as a calibrated confidence.

## Where to look first

| What | File |
|---|---|
| Final numbers per run | [`eval/final50_grading/summary_final50.csv`](eval/final50_grading/summary_final50.csv) |
| Paired comparisons (McNemar) | [`eval/final50_grading/mcnemar_final50.csv`](eval/final50_grading/mcnemar_final50.csv) |
| All 450 human labels | [`eval/final50_grading/labels_human_all450.csv`](eval/final50_grading/labels_human_all450.csv) |
| Tokens, € and latency per run | [`business/run_costs_role_c_final50.csv`](business/run_costs_role_c_final50.csv) |
| How the numbers are made | [`scripts/final50_report.py`](scripts/final50_report.py), [`scripts/calibrate.py`](scripts/calibrate.py) |
| Labelling rules | [`eval/LABELLING_GUIDE.md`](eval/LABELLING_GUIDE.md) |
| Decisions and lecture links | [`docs/role_C_decisions.md`](docs/role_C_decisions.md) (answers), [`docs/role_D_decisions.md`](docs/role_D_decisions.md) (testing) |
| Sources and AI use | [`SOURCES.md`](SOURCES.md), [`AI_USE_LOG.md`](AI_USE_LOG.md) |

**Which folders in `runs/` are the final runs.** Most of `runs/` is development (practice and dev questions, local models). The 9 graded final-50 runs:

```
runs/c_final50_closedbook_flashlite31_CB
runs/c_final50_gold_flashlite31_V1              runs/c_final50_dense_section_flashlite31_V1
runs/c_final50_gold_flashlite31_V1T             runs/c_final50_dense_section_flashlite31_V1T
runs/c_final50_gold_flashlite31_V2              runs/c_final50_dense_section_flashlite31_V2
runs/c_final50_dense_rerank_section_flashlite31_V2
runs/e_final50_longcontext_flashlite31
```

Each has `answers.jsonl`, `config.yaml` and `labels_human.csv`; the two V1T runs also have `calibration.json` and `reliability.svg`. Five more final-50 runs were run but not graded (V0 and V1D in gold and dense mode, V2 on fixed chunks; costs in the CSV above). The retrieval they use: `runs/b_dense_bgem3_section_8doc` and `runs/b_dense_rerank_bgem3_section_8doc`.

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
tests/               unit tests: uv run pytest tests (74 tests)
Regulations Assistant Hub.html   team hub: plan, roles, timeline
```

## Quick start

Everyone uses **Python 3.12** (pinned in `.python-version` and `pyproject.toml`), managed with [uv](https://docs.astral.sh/uv/). The answer step (`src/answer/`) is standard library only; PDF parsing, search and embeddings (Roles A and B) use the packages in `pyproject.toml` (numpy, PyMuPDF, rank-bm25, sentence-transformers, …). `pdftotext` (poppler) is needed for the page fixture.

First download the regulation PDFs from the team Google Drive into `document/` and keep the file names exactly as they are (`23_25.pdf`, `15_25.pdf`, …): chunk ids are built from them. The folder is git-ignored.

```bash
uv sync                                       # creates .venv with Python 3.12
uv run pytest tests                           # 74 tests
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
