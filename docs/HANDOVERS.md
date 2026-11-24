# How we work together: the hand-overs

Our system is a chain. Each role takes a file from the role before, does its part, and writes a file for the role after. If everyone writes their file **in exactly the agreed format**, every role can build and test alone, and the parts fit together at the end without surprises.

This page has two parts:
- **The hand-overs** (sections 1–7): what each file is, who writes it, who reads it, and what each field means. Each one has an **example file** with real text from our documents. Copy the example, keep the field names, and replace the content.
- **The workflow per role** (section 8): what each role does, step by step, to produce its file.

> Example values marked *illustrative* (scores, token counts, chunk ids that don't exist yet) only show the shape. Never report them.

---

## The chain at a glance

```
 document/*.pdf
      │  Role A reads the PDFs, cleans the text, cuts it into small pieces
      ▼
 data/processed/chunks.jsonl        + data/documents.json
      │  Role B turns the pieces into numbers (embeddings) and searches them for each question
      ▼
 data/processed/embeddings_<model>.npy   (one vector per piece, saved once)
 runs/<exp>/retrieval.jsonl              (top 5 pieces per question, with scores)
      │  Role C gives the pieces to the AI, which answers with sources or refuses
      ▼
 runs/<exp>/answers.jsonl
      │  Role D checks each answer against the correct answer
      ▼
 runs/<exp>/labels.csv  →  eval/results.csv
      │  Role E turns tokens and results into cost and a go/no-go
      ▼
 business/cost_inputs.csv  →  slides and reports

 Role D has two jobs, at two different times, so Role D appears twice below:
   at the start: the questions everyone uses   →  eval/questions.jsonl   (section 2)
   at the end:   the grades of every answer    →  labels.csv, results.csv (section 5)
```

There is **no vector database**. With about 270 pages (roughly 2,000 chunks), the embeddings fit in one small numpy file, and searching them is one matrix multiplication (milliseconds). Same results, nothing to install or keep running, and every line can be explained.

**Where the PDFs come from:** the team Google Drive, not git. Download them into `document/` and keep the file names exactly (`23_25.pdf`, `15_25.pdf`, …): document and chunk ids are built from them. `document/` is git-ignored.

---

## Three rules that hold everywhere

1. **Ids are the glue.** A document is named by its PDF file name without `.pdf` (`23_25`, `15_25`). A chunk id is built from the document and the PDF page: `<doc>_p<page, 3 digits>_<number on that page, 2 digits>`, e.g. `23_25_p022_03` = document 23/25, PDF page 22, third piece on that page. A question id is `q01` … `q50`. Never change an id once others use it.
2. **Page numbers are PDF page numbers** (what the PDF viewer shows, counting from 1), never the number printed on the paper. `data/documents.json` has the offset if you need the printed one.
3. **Every experiment is a folder in `runs/`, never overwritten.** Name it `<role letter>_<what>_<mode>_<model>`, e.g. `b_bm25_top5`, `c_v1_gold_qwen3b`, `e_longcontext_gemini`. It contains your output file(s) plus `config.yaml` with every setting needed to repeat it. Every number in a slide or report must come from one of these folders.

File types, in plain words:
- **`.jsonl`**: one record per line, each line is one JSON object. Easy to add to, easy to read in Python (`json.loads(line)`).
- **`.csv`**: a table, opens in Excel or Google Sheets. Save as **UTF-8** so German umlauts survive.
- **`.yaml`**: settings, one `key: value` per line.

---

## 1 · Role A → everyone: the documents and the chunks

**Files:** `data/documents.json` (list of documents) and `data/processed/chunks.jsonl` (the pieces).
**Example:** [`data/processed/chunks.example.jsonl`](../data/processed/chunks.example.jsonl). `data/documents.json` is already filled in; Role A checks every field and adds the three missing links.

**What a chunk is.** The AI can't read 270 pages per question, so we cut the documents into small pieces ("chunks"), ideally one paragraph each (e.g. one `(3)` of a §). The search then finds the 5 most relevant pieces.

| Field | Meaning | Example |
|---|---|---|
| `chunk_id` | unique id, pattern above | `23_25_p022_03` |
| `doc` | document id = PDF file name without `.pdf` | `23_25` |
| `version` | version of the document | `2024/2025` |
| `page` | PDF page the piece starts on (number) | `22` |
| `section` | § and paragraph, plus its title if known | `§ 18 (3) Wiederholung von Modulprüfungen` |
| `lang` | `de` or `en` | `de` |
| `text` | the cleaned text of the piece | `(3) Nicht bestandene Modulprüfungen …` |

Role A keeps these required fields unchanged and may add provenance fields:
`document_name` (original filename), `pages` (all contributing one-based physical
PDF pages), `page_start`, `page_end`, `chunking_method`, `chunk_index`,
`token_count`, and `heading_path`. `page` remains the first physical page
containing the chunk's body passage. `pages` also includes pages that contribute
repeated heading context. Unknown `version` values are empty, never guessed.

**Cleaning checklist** (found while testing): the PDFs glue sentence numbers to words ("1Macht der …"): separate them. Remove repeated page headers and footers ("Seite 248 Amtliches Mitteilungsblatt …"). Join words split across lines ("Prü-\nfung"). Skip duplicate `(1).pdf` files. Cover/editorial pages are retained unless the team agrees explicit per-document page exclusions; do not silently discard source pages.

**Until Role A delivers**, `scripts/make_page_chunks.py` writes one chunk per whole page to `data/fixtures/page_chunks.jsonl`. It is a stand-in only.

---

## 2 · Role D, first job → everyone: the questions

**File:** `eval/questions.jsonl` (the frozen 50) and `eval/practice.jsonl` (the 15 for tuning, same format).
**Example:** [`eval/questions.example.jsonl`](../eval/questions.example.jsonl)

| Field | Meaning | Example |
|---|---|---|
| `qid` | question id | `q01` |
| `question` | as a student would ask it | `How many times can I repeat a failed module exam?` |
| `lang` | `en` or `de` | `en` |
| `type` | `simple`, `tricky` or `no-answer` | `simple` |
| `gold_answer` | the correct answer, short | `At most twice. …` |
| `gold_pages` | where the answer is: list of `[doc, PDF page]`; for no-answer questions the near-miss pages | `[["23_25", 22], ["RStPO_23_25_EN", 20]]` |
| `gold_section` | § and paragraph, for humans | `RStPO § 18 (3)` |
| `author` | who wrote it (full name) | `Tales Thury Vieira Hauache` |
| `frozen` | `true` once locked: nobody tunes on it | `true` |

**Why pages, not chunk ids:** Role A may still change how the text is cut. Pages don't change, so the correct answers stay valid whatever the chunking. Search quality is then measured as "was a chunk from a gold page in the top 5?".

The team sheet (`document/3.4 … Questions.csv`) is the drafting place; Role D converts it into this file when the set is locked.

---

## 3 · Role B → Role C: what the search found

**File:** `runs/<exp>/retrieval.jsonl` + `runs/<exp>/config.yaml`
**Example:** [`runs/_example/retrieval.jsonl`](../runs/_example/retrieval.jsonl) (scores and some ids *illustrative*), [`runs/_example/config.yaml`](../runs/_example/config.yaml)

| Field | Meaning | Example |
|---|---|---|
| `qid` | question id | `q01` |
| `query` | the text actually searched (differs from the question if you rewrite it) | `How many times can I repeat …` |
| `method` | which search: `bm25`, `dense`, `hybrid_rrf`, `hybrid_rrf_rerank` | `hybrid_rrf` |
| `ranked_chunk_ids` | best first, at least 5 | `["RStPO_23_25_EN_p020_02", "23_25_p022_03", …]` |
| `scores` | one per id, same order, higher = better | `[0.0328, 0.0321, …]` |

One run = one search method over all questions. Role C reads the top 5 of each.

**The embeddings file** (written by Role B, read only by Role B's own search):

| File | Content |
|---|---|
| `data/processed/embeddings_<model>.npy` | one row per chunk, in the same order as the ids file; rows normalised to length 1 |
| `data/processed/embeddings_<model>.ids.json` | the list of `chunk_id`s, same order as the rows |

Rules: questions and chunks must be embedded with **the same model** (vectors from different models can't be compared, and you get no error, just bad results). When `chunks.jsonl` changes, re-embed. Write the embedding model's name into every run's `config.yaml`. About 2,000 chunks × 1,024 numbers ≈ 8 MB, so it can be committed and shared instead of everyone re-embedding.

---

## 4 · Role C → Role D and the demo: the answers

**File:** `runs/<exp>/answers.jsonl` + `config.yaml` (written automatically by `scripts/run_answers.py`)
**Example:** [`runs/_example/answers.jsonl`](../runs/_example/answers.jsonl) (token counts *illustrative*)

| Field | Meaning |
|---|---|
| `qid`, `type` | question id and type |
| `variant` | answer instructions used: `CB`, `V0`, `V1`, `V1D`, `V1T`, `V2` (see `src/answer/prompts.py`) |
| `answer` | the AI's answer with chunk ids in brackets |
| `answer_for_student` | the same with readable sources ("RStPO …, § 18 (3), PDF p. 22") |
| `cited_chunk_ids` | the chunks it cited (only ones it was shown) |
| `invalid_citations` | chunk ids it cited but was never shown: a warning sign |
| `abstained` | `true` if it refused ("This is not in the regulations I have.") |
| `confidence` | stated confidence 0–1 (variant `V1T` only), for calibration |
| `passage_ids` | the chunks it was given |
| `tokens_in`, `tokens_out`, `cost_eur`, `latency_s` | size, price and time of the answer, for Role E |

**Role E's long-context baseline** (all documents in the prompt, no search) writes answers in this same format with `variant: "LC"`, so Role D grades it the same way.

---

## 5 · Role D, second job → everyone: the grades and the results

**Files:** `runs/<exp>/labels.csv` (one row per answer) and `eval/results.csv` (one row per experiment)
**Examples:** [`runs/_example/labels.csv`](../runs/_example/labels.csv), [`eval/results.example.csv`](../eval/results.example.csv)

`labels.csv`:

| Column | Meaning |
|---|---|
| `qid`, `variant` | which answer |
| `label` | `correct`, `partial`, `wrong`, `refused_ok` (rightly refused), `refused_wrong` (refused although the answer was there) |
| `cited_page_supports_claim` | `yes` / `no` / empty if refused: does the cited source really say it? A `no` counts as a hallucination |
| `note` | one line on why, especially for `partial` and `wrong` |
| `labelled_by` | a person's name, or the AI judge's model name |

`results.csv`: one row per experiment with the counts, accuracy and its 95% range, hallucination rate, penalty score (+1 correct, 0 refusal, −3 wrong), calibration (Brier, for `V1T`), € per answer, median latency, and Role B's recall@5.

When human and AI-judge labels both exist, keep both files (`labels_human.csv`, `labels_judge_<model>.csv`): comparing them is Role D's experiment.

---

## 6 · Role E: cost inputs

**File:** `business/cost_inputs.csv`
**Example:** [`business/cost_inputs.example.csv`](../business/cost_inputs.example.csv)

One row per number used in the business case: `item`, `value`, `unit`, `source`, `source_grade` (A/B/C as in `SOURCES.md`), `checked_on`, `checked_by`. Token counts per answer come from the final run's `answers.jsonl`, never from estimates.

---

## 7 · Everyone: logs

- `logs/<your-name>.md`: your work log, from [`logs/_template.md`](../logs/_template.md).
- `AI_USE_LOG.md`: one row per piece of work an AI tool produced.
- `SOURCES.md`: one row per source you cite, with its grade.

## 8 · The workflow per role, step by step

A suggestion to start from; each role owns its part and can change the method, as long as the output file keeps the format above.

### Role A · Data: PDFs → chunks
1. **Extract text page by page** (PyMuPDF or `pdftotext`), keeping the PDF page number of every line.
2. **Clean:** see the cleaning checklist in section 1 (headers/footers, glued sentence numbers, hyphenation, broken umlauts and § signs).
3. **Find the structure:** where each § and each numbered paragraph `(1)`, `(2)` starts. That becomes `section`.
4. **Chunk twice** (the experiment), using the fast `BAAI/bge-m3` tokenizer:
   - fixed-size: 500 tokens with 50-token overlap → `data/processed/chunks_fixed.jsonl`;
   - section-based: keep related paragraphs together under a 500-token maximum, repeat heading context, and split oversized paragraphs with 50-token overlap → `data/processed/chunks_section.jsonl`.
   The team picks one as `chunks.jsonl`.
5. **Check:** every gold page of the questions has at least one chunk; spot-check a few chunks against the PDF; ids follow the pattern.
6. **Commit the chunk files** (small text files), so everyone uses identical chunks.

### Role B · Search: chunks → ranked chunks
1. **Load** `chunks.jsonl`.
2. **BM25** (`rank_bm25`): build the index in memory at the start of each run (about a second; nothing saved). Lower-case, and stem or split German compounds, or *Prüfungsausschuss* never matches *Ausschuss*.
3. **Embeddings**, once per chunk file. Easiest: an embedding model through Ollama, which everyone installs anyway (e.g. `ollama pull bge-m3`, multilingual DE + EN), called over HTTP with the standard library. Save as described in section 3.
4. **Per question:**
   - BM25 scores;
   - embed the question, dot product with all chunk vectors (dense);
   - hybrid: merge the two rankings with **reciprocal rank fusion** (score = Σ 1/(60 + rank), about 5 lines);
   - optionally rerank the top 20 with a reranker.
   Write the result to `runs/b_<method>_<model>/retrieval.jsonl`.
5. **Score without any LLM: recall@5** = share of questions where a chunk from a gold page is in the top 5. Report English and German questions separately. Takes seconds, so tune on the practice questions with it.
6. **Experiment:** BM25 / dense / hybrid / hybrid + rerank, on both chunk files.

Why hybrid: BM25 misses English questions against German text ("laptop" vs *Hilfsmittel*); embeddings miss exact terms and numbers (§ 18, "5,0", *Freiversuch*) and can pull in a similar but outdated paragraph. Hybrid needs both.

**Role B can start today** on the page-level stand-in (`scripts/make_page_chunks.py`) and swap in Role A's chunks later: only the file name changes.

### Role C · Answers: ranked chunks → answers
1. **Gold mode** (the correct pages are given; tests the answer step alone):
   `uv run python scripts/run_answers.py --exp c_<variant>_gold_<model> --mode gold --variant V1 --provider ollama --model qwen2.5:3b`
2. **Retrieval mode** (uses Role B's file; adds search errors):
   `... --mode retrieval --retrieval runs/b_hybrid_rrf_<model>/retrieval.jsonl`
3. Compare variants (`CB`, `V0`, `V1`, `V1D`, `V1T`, `V2`) and classify failures with lecture 05's four causes: retrieval miss, passage ignored, outdated passage, citation does not support the claim. Calibration (Brier, reliability diagram) from `confidence` in `V1T`.

### Role D · Testing: questions in, grades out
1. **Start:** convert the team sheet into `eval/questions.jsonl` (50, frozen) and `eval/practice.jsonl` (15, for tuning); check every `gold_pages` entry against the PDF.
2. **End:** label each answer by hand (`labels_human.csv`) and with an AI judge (`labels_judge_<model>.csv`; the judge is never the model under test, gets the gold answer and a rubric).
3. Fill `eval/results.csv`: accuracy with 95 % range, hallucination rate, penalty score, McNemar's test for paired comparisons; Role B's recall@5 and Role C's Brier go in the same table.

### Role E · Business & law: results → cost and go/no-go
1. **Long-context baseline:** all documents in the prompt, no search; write `answers.jsonl` with `variant: "LC"` so Role D grades it like everything else.
2. **Cost:** tokens from the final run's `answers.jsonl` × a paid-tier price from `business/cost_inputs.csv` = € per answer.
3. EU AI Act, maturity/hype, `SOURCES.md`, slides.

---

## How to start (for each role, day 1)

1. Download the PDFs from the team Google Drive into `document/` (keep the file names), clone the repo, `uv sync`, `uv run python -m unittest discover tests`.
2. Copy your example file, rename it (drop `.example`), and produce **two or three real rows by hand** before writing any code. That shows whether the format fits your idea.
3. Commit your first real file on a branch, open a pull request, ask one teammate to check the format.
4. Then automate it.
