# How we work together: the hand-overs

Our system is a chain. Each role takes a file from the role before, does its part, and writes a file for the role after. If everyone writes their file **in exactly the agreed format**, every role can build and test alone, and the parts fit together at the end without surprises.

This page lists every hand-over: what the file is, who writes it, who reads it, and what each field means. Each one has an **example file** with real text from our documents. Copy the example, keep the field names, and replace the content.

> Example values marked *illustrative* (scores, token counts, chunk ids that don't exist yet) only show the shape. Never report them.

---

## The chain at a glance

```
 document/*.pdf
      │  Role A reads the PDFs, cleans the text, cuts it into small pieces
      ▼
 data/processed/chunks.jsonl        + data/documents.json
      │  Role B searches the pieces for each question
      ▼
 runs/<exp>/retrieval.jsonl         (top 5 pieces per question, with scores)
      │  Role C gives the pieces to the AI, which answers with sources or refuses
      ▼
 runs/<exp>/answers.jsonl
      │  Role D checks each answer against the correct answer
      ▼
 runs/<exp>/labels.csv  →  eval/results.csv
      │  Role E turns tokens and results into cost and a go/no-go
      ▼
 business/cost_inputs.csv  →  slides and reports

 Role D also writes the questions everyone uses:  eval/questions.jsonl
```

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

**Cleaning checklist** (found while testing): the PDFs glue sentence numbers to words ("1Macht der …"): remove them. Remove page headers and footers ("Seite 248 Amtliches Mitteilungsblatt …"). Join words split across lines ("Prü-\nfung"). Skip the duplicate `(1).pdf` files and the cover and editorial pages.

**Until Role A delivers**, `scripts/make_page_chunks.py` writes one chunk per whole page to `data/fixtures/page_chunks.jsonl`. It is a stand-in only.

---

## 2 · Role D → everyone: the questions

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

## 5 · Role D → everyone: the grades and the results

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

## How to start (for each role, day 1)

1. Clone the repo, `uv sync`, `uv run python -m unittest discover tests`.
2. Copy your example file, rename it (drop `.example`), and produce **two or three real rows by hand** before writing any code. That shows whether the format fits your idea.
3. Commit your first real file on a branch, open a pull request, ask one teammate to check the format.
4. Then automate it.
