# Work log: Chang Hsuan Yang (Role C · Answers)

One entry per working day. What I tried, what failed, what I changed, with pointers to files and runs.

---

## 2026-11-23

### My role: C · Answers (cited answer or refusal)

**What I built**
- `src/answer/`: the answer step. It takes passages, asks the model, and returns an answer with citations, or the fixed refusal sentence.
  - One model wrapper for all providers (Ollama, Gemini, Grok): teammates choose their own model, and the final run uses one shared model.
  - Parsing: reads the citations, flags citations of pages the model was never shown, detects refusals and reads stated confidence.
- `scripts/run_answers.py`, with two modes:
  - gold mode: the correct pages are given, which tests my step alone;
  - retrieval mode: uses Role B's results.
  Every run is saved in `runs/` with its settings.
- Six variants to compare:
  - CB: closed-book, no documents;
  - V0: grounded, no refusal rule;
  - V1: strict citations + refusal;
  - V1D: "it depends" with a quoted condition;
  - V1T: confidence target from Kalai et al. 2025 (lecture 05);
  - V2: told which rule version applies to whom.

**Why this design** (links to the lecture)
- Grounding vs closed-book repeats lecture 05's comparison (Magesh et al.: legal tools with retrieval still hallucinate 17–33%).
- A fixed refusal sentence makes refusals countable.
- V1T: grading that rewards guessing causes hallucination, so a wrong answer costs t/(1−t) points.
- No confidence number is shown to students (lecture 06, UX for uncertainty).

**First experiment:** 13 practice questions (`eval/dev/`, not part of the 50) × 6 variants on qwen2.5:3b, locally, gold mode.

| Variant | Correct | Partial | Wrong | Wrong refusal |
|---|---|---|---|---|
| CB | 1/11 | 2 | 8 | 0 |
| V0 | 8/11 | 0 | 3 | 0 |
| V1 | 8/11 | 1 | 1 | 1 |
| V1D | 7/11 | 1 | 1 | 2 |
| V1T | 7/11 | 2 | 0 | 2 |
| V2 | 7/11 | 3 | 1 | 0 |

All columns count the 11 answerable questions. On the 2 no-answer questions only V0 went wrong (it invented a working-hours limit). Source: `eval/dev/review_c_dev_gold_qwen3b.csv` (question, gold answer, model answer and label on one row). Runs: `runs/c_dev_gold_qwen3b_*`.
*Updated 30 Nov with my own labels* (the first version used Claude Code's first-pass labels, counted V0's no-answer error as wrong and left partials out). Changes: CB 2 → 1 correct (dev-c-03), V0 7 → 8 (dev-c-09), V1, V1T and V2 one correct fewer each (dev-c-06).

**What I learned**
1. Closed-book makes things up: "MPMD is taught in German", "the colloquium is not public".
2. Without a refusal rule (V0) it answers unanswerable questions: it calculated a "maximum work hours" from the total workload.
3. Strict rules trade wrong answers for wrong refusals. V1T: 0 wrong, 2 wrong refusals.
4. The 3B model can't give confidence. It stated one on 3 of 13 answers, always 100%, so calibration needs the bigger model.
5. V1D failed. A diagnostic showed why: the model links "aids" to the rule but not "laptop" (the regulation says *Hilfsmittel*). That's a wording gap for search and query rewriting, not a prompt problem. I didn't patch the prompt for that one question, to avoid tuning to it.
6. The 3B model is unstable: the answer flipped with the order of the pages, and it cited p. 23 for text on p. 17.

**What failed / what I changed**
- Confidence not read: the model wrote "Confidence: 100%" at the end of a sentence, so the parser missed it. Fixed, with a test.
- A refusal not detected: "not available" wasn't counted. Fixed.
- The V1T prompt contradicted itself: "refusal sentence and nothing else" vs. "always add confidence". Fixed.

**My test questions**
- 10 German questions for the frozen set: 6 simple, 2 tricky, 2 no-answer. Each was checked against the exact PDF page and paragraph, with English translations.
- 13 practice questions for my own tuning, in `eval/dev/`.

### My contributions to the team (beyond Role C)
- `CLAUDE.md`: project conventions (documents and versions, which rule wins, file formats, evaluation rules, course rules for AI tools).
- GitHub repo setup: private repo, README, AI-use log, sources list, `.gitignore`.
- Python 3.12 pinned with uv for everyone.
- Team question sheet:
  - fixed the encoding, so umlauts showed correctly in Excel;
  - repaired corrupted § signs in a teammate's rows;
  - flagged issues in teammates' rows: a page range turning into a date, and "more than" vs "at least two years".
- Shared docs: a team glossary of 68 terms, and a demo layout sketch (3 screens) for the team to review.
- Hand-over design for all roles (`docs/HANDOVERS.md`): the chain of files A → B → C → D → E, every field explained, three rules (id patterns, PDF page numbers, one folder per run), day-one steps. One example file per format with real document text: `data/documents.json`, `data/processed/chunks.example.jsonl`, `eval/questions.example.jsonl`, `runs/_example/` (retrieval, answers, labels, config), `eval/results.example.csv`, `business/cost_inputs.example.csv`, `logs/_template.md`.
  - Design decisions: chunk ids `<doc>_p<page>_<nn>` (e.g. `23_25_p022_03`); correct answers point to pages, not chunk ids, so Role A can change the chunking without Role D redoing the gold answers.
  - Adjusted my code to match: citation check accepts paragraph chunk ids; gold mode takes all chunks on the gold pages; the runner reads `gold_pages` from `questions.jsonl`.
- Kick-off deck (16 slides, with speaker notes) to present the setup, the chain of roles, the data in each layer and how to start, to a team with no RAG experience.
- Review sheet format for grading (`eval/dev/review_c_dev_gold_qwen3b.csv`): question, gold answer, model answer and label on one row, with columns for my own verdict. Replaces the separate labels file.
- Team set-up, later on 23 Nov:
  - names for roles A–E in `README.md` and `CLAUDE.md`;
  - the PDFs come from the team Google Drive, not git: `document/` is git-ignored, and the README says to keep the file names (the ids are built from them);
  - hand-over guide: explained why Role D appears twice (questions at the start, grades at the end); added the embeddings file (one numpy file, no vector database) and a step-by-step workflow for every role (section 8);
  - deck: updated 5 slides to match (search, chain, repo, day one, documents) and added a slide for Role E (17 slides now).
- Advice to Role B, written into the guide: no vector database at our size (about 2,000 chunks); embeddings worth testing because English questions must find German text; hybrid needs both BM25 and embeddings; easiest embedding route is a model through Ollama.
- Lecture material reviewed: the case-study brief and lectures 04–06, and suggested changes to the plan: closed-book baseline, penalty score, calibration, McNemar's test.

### AI use (also in `AI_USE_LOG.md`)
Claude Code generated the answer-step code, scripts, tests, CLAUDE.md, the glossary, the demo sketch, the hand-over guide and templates, and the kick-off deck. I gave the specs and decided the variant design and the hand-over structure.

What the AI got wrong, caught during review (for the AI-use slide):
1. Wrong line endings when appending to the CSV.
2. Absolute home-folder paths saved in run configs.
3. The V1T prompt contradicting itself.
4. The confidence parser missing bold and inline formats.
5. The model wrapper retried on server errors but not on timeouts, which is what the overloaded free tier actually did (found 26 Nov).
6. The wrapper counted only visible output tokens; thinking models bill hidden reasoning tokens too, so cost per answer would have been far too low (found 26 Nov).
7. A log edit by the AI deleted the start of an existing line in this work log; caught on the next edit and restored.

## 2026-11-26

**Calibration script** (`scripts/calibrate.py`, maths in `src/answer/calibration.py`): reads a V1T run and the labels, writes `calibration.json`, `calibration_bins.csv` and `reliability.svg` into the run folder.
- Only answered questions count: the prompt defines confidence as "probability that a direct answer would be correct", and a refusal has no answer to check.
- Brier score next to a reference Brier (always stating the overall accuracy), so the number means something; ECE and few bins (0–50, 50–75, 75–90, 90–100 %) because n is small.
- Also checks whether the model followed its own target: answers below t, refusals at or above t.

First run on the qwen2.5:3b practice run: only 1 of 9 answers had a confidence, so no calibration result yet. It did show a new problem: the model refused on dev-c-08 and dev-c-12 while stating 100 % confidence, so it doesn't follow its own target. Needs the bigger model.

**Testing it:** unit tests for the maths (`tests/test_calibration.py`), plus end-to-end tests that run the script on made-up runs with known answers (`tests/test_calibrate_script.py`): a well-calibrated model (says 80 %, right 8 of 10: Brier 0.16, ECE 0), an overconfident one (says 100 %, right 5 of 10: Brier 0.5, worse than the 0.25 reference), refusals, missing confidence, missing labels, `partial`, and both label formats. ~~Still to do: check about 5 real answers by hand once the bigger model has run.~~ Done: all 288 practice answers labelled by hand (30 Nov).

**Gemini free key added** (in my local `.env`, not committed).
- `gemini-2.5-flash` is no longer available to new users (HTTP 404); `gemini-3.8-flash` and `gemini-3.5-flash` timed out or returned 503 "high demand" on 26 Nov; `gemini-3.1-flash-lite` answers in about 1–2 s.
- Fix: the model wrapper retried only on HTTP 429/5xx, not on timeouts or dropped connections. Added both, with tests (`TestRetries`). Free-tier overload is a risk for the shared final run: run it early and leave time.
- Smoke test on flash-lite (2 practice questions, V1T): both stated a confidence and cited correctly. But again "Confidence: 100%" after a refusal: the model reports how sure it is about refusing, not "the chance a direct answer would be correct" as the prompt says. To look at on the practice set.
- Full practice run on flash-lite: 6 variants × 13 questions in gold mode (`runs/c_dev_gold_flashlite31_*`), about 10 minutes, no errors. Review sheet: now part of `eval/dev/review_c_dev21_gold_flashlite31.csv` (first-pass labels by Claude Code; mine go in `your_label`).

| Variant | qwen2.5:3b correct / partial / wrong / wrong refusal | flash-lite correct / partial / wrong / wrong refusal |
|---|---|---|
| CB | 1 / 2 / 8 / 0 | 2 / 4 / 5 / 0 |
| V0 | 8 / 0 / 3 / 0 | 10 / 1 / 0 / 0 |
| V1 | 8 / 1 / 1 / 1 | 10 / 0 / 0 / 1 |
| V1D | 7 / 1 / 1 / 2 | 8 / 3 / 0 / 0 |
| V1T | 7 / 2 / 0 / 2 | 10 / 0 / 0 / 1 |
| V2 | 7 / 3 / 1 / 0 | 9 / 1 / 0 / 1 |

(answerable questions, n = 11; on flash-lite all grounded variants handled the 2 no-answer questions correctly, V0 with a soft refusal instead of the fixed sentence; closed-book invented a working-hours limit. *Updated 30 Nov with my own labels:* flash-lite CB 1 → 2 correct (dev-c-03), V1D 9 → 8 (dev-c-07); the first version also counted CB's no-answer error as wrong)

What changed with the bigger model:
1. Grounded answers are almost all right; closed-book still makes things up (four weeks instead of three, 10 participants instead of seven, a "20 hours per week" limit).
2. V1D worked for the first time on the laptop question: it quoted the condition ("Zulässige Hilfsmittel sind durch den/die Prüfer*in rechtzeitig bekannt zu geben") with a citation, where V1, V1T and V2 refused. But it gave only the German quote, no English answer.
3. V2 invented a version rule: "students enrolled before this date must register themselves". No passage says that. Version-aware prompting can make the model guess about versions it wasn't shown: something to watch in V2.
4. V0 and V1D added "approval of the examination board" for group theses: RStPO says *Prüfungskommission*, and MPMD's own rule (the examiner agrees) takes precedence. A translation and precedence slip.
5. Calibration: flash-lite stated a confidence on every answer (13/13), but always 100 %, and every answered question was right, so Brier = 0 says nothing. It also stated 100 % on all 3 refusals. The practice questions are too easy to test calibration; it needs harder questions or the frozen 50.

**8 harder practice questions** (dev-c-14 to dev-c-21), because the first 13 were too easy to test calibration. Now 21: 9 simple, 8 tricky, 4 no-answer; 3 in German. Each checked against the PDF page, and against the frozen 50 so they don't test the same sentence.
- Cohort traps: printed thesis copy for a 2024 student (2019 rule still applies: the 2022 amendment only changes § 7 (3), § 13 and Anlage 3 and adds Anlage 5, the module overview); electives for a 2022 student (amendment: MPMD 1.4 and 3.5, at least 3 per winter semester).
- Rule vs exception: failed colloquium (repeat the colloquium, not the thesis); finally failed elective (can be replaced once).
- Number and vocabulary traps: group oral exam of five (the limit is four); "Multiple-Choice" vs *Antwort-Wahl-Verfahren*.
- Near misses: maximum class size for an elective (only a minimum exists); elective deadline for a 2026 student (no date; "1 August" is the older cohort's rule).

Run on flash-lite, all 21 questions × 6 variants (`runs/c_dev21_gold_flashlite31_*`; the first 13 came from the cache, identical). Review sheet for all 21: `eval/dev/review_c_dev21_gold_flashlite31.csv`.

| Variant | 8 new questions: correct / partial / wrong / wrong refusal | all 21 |
|---|---|---|
| CB | 0 / 2 / 6 / 0 | 2 / 6 / 12 / 0 |
| V0 | 5 / 0 / 1 / 0 | 15 / 1 / 1 / 0 |
| V1 | 4 / 1 / 1 / 0 | 14 / 1 / 1 / 1 |
| V1D | 3 / 0 / 2 / 1 | 11 / 3 / 2 / 1 |
| V1T | 4 / 1 / 1 / 0 | 14 / 1 / 1 / 1 |
| V2 | 6 / 0 / 0 / 0 | 15 / 1 / 0 / 1 |

(all questions; correct refusals not shown, so closed-book's "wrong" includes its invented answers to the no-answer questions. *Updated 30 Nov with my own labels:* all 21, CB 1 → 2 correct and V1D 12 → 11, the same two rows as above)

1. The cohort questions separate the variants. Printed thesis copy (dev-c-14): every variant except V2 applied the 2024 "digital only" rule to a student under the 2019 rules; V2 alone picked the right version. This is the first real evidence for V2.
2. V1T was wrong on dev-c-14 while stating 100 %. First real calibration result: Brier 0.125 vs 0.109 for a model that always states its accuracy, so the stated confidence is worse than useless here (99 % stated on average, 88 % right; only 3 answers below 100 %).
3. V1D got worse on the new set: it applied the wrong version on the electives question and refused the colloquium question in German. The conditional rule seems to distract this model.
4. Near misses: no grounded variant invented a maximum class size or a deadline date; closed-book invented both ("30 students", "LSF registration period").

**Prompt version p2 for V1D, V1T, V2** (tuned on the practice set only; history in `src/answer/prompts.py`, `prompt_version` now in every `config.yaml`). Rerun on all 21 (`runs/c_dev21p2_gold_flashlite31_*`, labels in `eval/dev/review_c_dev21p2_gold_flashlite31.csv`).

| Variant | p1 correct / partial / wrong / wrong refusal | p2 |
|---|---|---|
| V1D | 11 / 3 / 2 / 1 | 14 / 2 / 1 / 0 |
| V1T | 14 / 1 / 1 / 1 | 15 / 0 / 1 / 1 |
| V2 | 15 / 1 / 0 / 1 | 14 / 2 / 0 / 1 |

(17 answerable; all variants handled the 4 no-answer questions in both versions; V1D p1 updated 30 Nov with my own labels, was 12 / 2 / 2 / 1)
- V1D: the fix worked. Laptop question now explained in English with the quote as support; the colloquium question no longer refused; the electives question now uses the right version.
- V1T: refusals now come with 0 % (was 100 %), so the model follows its own target. But answers are still all 100 %, including the wrong one (dev-c-14): Brier 0.0625 vs 0.0586 reference. Prompting alone doesn't fix overconfidence on this model.
- V2: the invented older-cohort rule (dev-c-10) is gone, but a new misapplication appeared (dev-c-09: RStPO presented as the rule "for all other students"). Net: no better.
- Caution: n = 17; a difference of one answer is noise, and some answers changed wording although the relevant rule didn't change.

**qwen2.5:3b with the p2 V1T prompt** (21 questions, local, `runs/c_dev21p2_gold_qwen3b_V1T`, labels in `eval/dev/review_c_dev21p2_gold_qwen3b.csv`): to see whether the clearer confidence rule helps a small model.

| V1T | answers with a confidence | answered questions with a confidence | correct / partial / wrong / wrong refusal |
|---|---|---|---|
| qwen 3B, p1 (13 questions) | 3 / 13 | 1 / 9 | 7 / 2 / 0 / 2 (of 11; was 8 / 1 / 0 / 2 before my labels) |
| qwen 3B, p2 | 8 / 21 | 3 / 9 | 6 / 2 / 2 / 7 (of 17) |
| flash-lite, p2 | 21 / 21 | 16 / 17 | 15 / 0 / 1 / 1 (of 17) |

- The clearer wording helped only a little: still no confidence on 6 of 9 answers, and the 3 it gave were all 100 %. Two refusals still came with 100 %. Calibration is impossible on this model.
- The harder questions break the 3B model: 7 wrong refusals out of 17, one answer that pasted unrelated passage text, one that gave the right answer and then the refusal sentence.
- Finding for the report: verbal confidence needs a capable model. On the small model it is missing or always 100 %; on flash-lite it is present but still 100 % on a wrong answer.

**gemini-3.8-flash, second try:** answered a 1-word test in 62 s, but the 21-question V1T run failed again with 503 "high demand" (the first question took 8 minutes of retries, the second gave up). Deleted the partial run; to retry at a quieter time.
- Found a cost bug while testing: 3.8-flash is a "thinking" model. The 1-word reply had 8 input and 1 output token, but 83 in total: 74 hidden reasoning tokens, billed as output. The wrapper only recorded the visible tokens. Fixed: `tokens_out` now includes reasoning tokens, and `tokens_reasoning` shows them separately; test added; hand-over guide tells Role E. Deleted the one cached answer saved without them.

**Team:** Angela updated `business/cost_inputs.example.csv` (24 Nov); I matched the Role E slide in the deck to her new row names and source grades.

## 2026-11-27

**gemini-3.8-flash overnight retry (V1T, prompt p2, 21 practice questions, gold mode):** a script retried the run every 15 minutes from 00:11 to 09:10 (35 attempts), then three more tries at 09:11–09:24. Result: **1 of 21 answers**. No results to compare; the partial run stays in `runs/c_dev21p2_gold_flash38_V1T/` (not committed).
- 00:11–08:54: every attempt failed with HTTP 429 "You exceeded your current quota". The first question (dev-c-01) got through at 01:35; every later attempt stopped at dev-c-02.
- From 09:09: the error changed to HTTP 503 "high demand", then a timeout after 5 tries. The quota block lifting around 09:00 CET fits a daily limit that resets at midnight Pacific time (confirmed 1 Dec: Google's rate-limit page says "Requests per day (RPD) quotas reset at midnight Pacific time", see `SOURCES.md`). My guess, not checked: yesterday's test calls used up the free daily limit, so retrying overnight could not help.
- The one answer: 1,183 input tokens and 288 output tokens, of which **239 are hidden reasoning** (about 6× the visible answer); 55 s; stated confidence 100%. One answer is no evidence for accuracy, but it shows what a thinking model costs: Role E has to price `tokens_out`, not the visible answer.
- Conclusion: on the free tier, `gemini-3.8-flash` cannot carry the final run (50 questions × 6 variants × 2 modes at about 1 min per answer, with a small daily limit and frequent 503s). I'll propose `gemini-3.1-flash-lite`, which finished every run on 26 Nov.
- What went wrong in my set-up (with Claude Code): the loop's stop rule ("give up at 09:00") ended it just when the quota reset. A retry loop for a daily quota should wait for the reset, not stop at it. To check: the real daily limit for 3.8-flash at https://ai.dev/rate-limit.

## 2026-11-30

**Q&A with Thilo, his answers (my notes, in his words where I have them):**
- "If chunking is not important, then pre-index is a better way. It depends on the answer." My reading: don't spend time tuning chunking unless it changes the answers; index the documents once in advance, and let answer quality decide whether the chunking comparison matters. "Pre-index" could also mean a ready-made index, so I still need to confirm what he meant.
  - For Role A: judge fixed vs section chunks by answer accuracy, not only recall@5 (to raise with Sujay; I have not changed shared docs).
  - For me: gold mode uses gold pages, so it doesn't depend on chunking. `scripts/make_page_chunks.py` already gives a page-level pre-index of all documents, a possible fallback for retrieval mode if the chunks stay incomplete.
- "Evals don't need to follow certain cross-validation holdouts." Our split (50 frozen test questions + separate practice questions) is fine; we don't need lecture 05's 40 dev / 10 held out. In the report: "split chosen by design, confirmed with the lecturer on 30 Nov". The rule not to tune on the 50 stays.

**Review of all four practice sheets** (288 rows, my labels and notes in `your_label` / `your_note`): I agreed with Claude Code's first pass on 281 rows and changed 7 (flash-lite p1: dev-c-03 CB → correct, dev-c-07 V1D → partial; qwen 13 questions: dev-c-03 CB → partial, dev-c-06 V1/V1T/V2 → partial, dev-c-09 V0 → correct). Claude Code checked the facts and paragraph numbers in my notes against the PDFs; no corrections. Tables above updated. None of the V1T labels with a stated confidence changed (the one V1T change, qwen dev-c-06, had no confidence line), so the calibration numbers stay the same; they are now computed from my labels.

**Rule I used for partial vs correct** (to agree with Tales before the 50 are labelled):
- **correct:** every part the question asks is answered and right. Gold-answer details the question didn't ask for may be missing (e.g. the non-public deliberation in dev-c-06).
- **partial:** the core is right, but a part the question asks for is missing (dev-c-18: the exam duration), a claim is invented or overstated, or the key sentence stays in German in an English answer.
- **wrong:** the core is wrong, the wrong version is applied (dev-c-14), or a no-answer question gets an invented answer.
- **refused_ok:** also a soft refusal without the fixed sentence, if it says the documents don't give the fact and invents nothing (dev-c-21).
- Missing citations or a missing `Confidence:` line go in the note, not the label (for Role D's `cited_page_supports_claim`).
- Borderline: dev-c-07 V1D p1 (omits the three working days and leaves "who decides" in German): I chose partial.

**PDF check of the 8 harder practice questions:** I checked dev-c-14, 15, 20 and 21 against the PDFs by hand. All four gold answers hold. One correction to the notes: the 2022 amendment (19/22) also adds Anlage 5, the module overview (Nr. 5), so it changes § 7 (3), § 13 and Anlage 3 *and adds* Anlage 5. § 9 (6) is still untouched, so dev-c-14's answer stands. Updated in `eval/dev/chang_hsuan_yang_dev.csv` and the 26 Nov entry. The practice set (21 questions) is now final.

**calibrate.py fix:** an answer without the fixed refusal sentence but labelled `refused_ok` (dev-c-21) was left out of the Brier score without being listed. It is now listed as `answered_but_labelled_refused` (test added). Reran all five V1T runs; dev-c-21 shows up in both 21-question flash-lite runs. The 13-question flash-lite run uses the labels from the 21-question sheet (same 13 answers, word for word).

**For Role E:** every answer stores `tokens_in`, `tokens_out` (incl. hidden reasoning), `cost_eur` (0 on the free tier) and `latency_s`, but there was no summary per run. New `scripts/summarize_runs.py`: one row per run folder with average tokens per answer, € per answer at a given paid-tier price, and median latency; column names match `eval/results.csv` and `business/cost_inputs.csv`. Practice runs on flash-lite: about 1,450 input and 55 output tokens per grounded answer, median latency 1–2 s; Angela's long-context run sends about 138,500 input tokens per question (mock run, which counts characters ÷ 4), roughly 100× more. Gold-mode practice numbers only: the business case needs the final run.
- Saved the summary of all 22 committed Role C practice runs as `business/run_costs_role_c_practice.csv` (no price given, so cost is 0; Role E adds the paid-tier price). The 13-question flash-lite runs are the first 13 answers of the 21-question runs (same cached answers), so don't count both.

**Reviewed and merged Angela's PR #3** (`scripts/run_longcontext.py`, the long-context baseline for Role E): checked that its imports from `run_answers.py` and `pipeline.py` exist, ran the dry run (8 documents, 270 pages, about 153k tokens by its own estimate, characters ÷ 3.5) and a mock run on 2 practice questions, and ran all tests. Approved with five non-blocking suggestions: use flash-lite rather than 3.8-flash, state which documents go into the prompt, a clear error when the chunk file is missing, send the API key in a header instead of the URL, add a PR description and commit message.

**My contributions to the team, 26–30 Nov** (beyond Role C):
- Tested which Gemini models work on the free tier for the shared-model decision: 2.5-flash is retired for new users, 3.8-flash hit the daily quota and 503s, flash-lite finished every run.
- Retry on timeouts and dropped connections in the shared model wrapper (`src/answer/llm.py`), used by every role's runs, including Role E's long-context script.
- Hidden reasoning tokens counted as billed output (`tokens_out`, `tokens_reasoning`), so Role E's cost per answer isn't too low for thinking models; hand-over guide updated for Role E.
- Labelling rule for partial vs correct, written for Role D to agree before the 50 are labelled.
- Review of Role E's PR #3, with test runs.
- `scripts/summarize_runs.py` (tokens, cost at a paid-tier price, median latency per run) and the summary of all 22 Role C practice runs in `business/run_costs_role_c_practice.csv`, so Role E doesn't have to run it for our part.

### Open / next
- Blockers:
  - Role D: practice set, the 50 locked, label format;
  - Roles A and B: `chunks.jsonl`, `retrieval.jsonl`;
  - team: choice of the shared model.
- Next: agree the partial vs correct rule with Tales; ~~check dev-c-14, 15, 20 and 21 in the PDFs~~ (done 30 Nov); propose `gemini-3.1-flash-lite` as the shared model (see 27 Nov); tell Role B about the laptop/*Hilfsmittel* gap.
- Before presenting the kick-off deck: check the slides render (especially the chain slide), share the deck, glossary and demo sketch.
- ~~Role A: fill the three missing links in `data/documents.json` (15_25, 14_25, module handbook).~~ Done (PR #16; checked 3 Dec).
- For Thilo (asked 30 Nov; open items still to confirm):
  - Is gold vs retrieval a valid way to separate my errors from search errors?
  - ~~Our 50 + 15 split vs his "40 development / 10 held out" advice.~~ Answered 30 Nov: our split is fine.
  - Is a free-tier model acceptable?
  - Is the RAG sandbox available?

## 2026-12-01

**Review of Role E's PR #10** (`--mode longcontext` in `scripts/run_answers.py`, practice run `runs/e_dev21_longcontext_flashlite31`). Checked on the branch: 42 unit tests OK; `--estimate-only` on the 21 practice questions prints 270 chunks from 8 documents, ~132,700 input tokens per question (characters ÷ 4), ~€0.62 for 21 at €0.2238 per 1M, and calls no model; `scripts/summarize_runs.py` on the run gives 143,307 input and 64 output tokens per answer, €0.032158 per answer, median latency 2.8 s. Approved and merged. Three non-blocking items left for Angela:
- retire the older `scripts/run_longcontext.py` (PR #3) once she confirms this is the runner, so there is one long-context runner;
- a guard against `--mode longcontext --variant CB`: the pipeline drops all passages for CB (`src/answer/pipeline.py:30`), so that run would be closed-book but tagged `LC`;
- record the source of the 0.2238 / 1.3426 €/1M prices in `business/cost_inputs.csv`, and log her AI use.
Also noted: `data/fixtures/page_chunks.jsonl` is git-ignored, so rerunning needs `scripts/make_page_chunks.py` first.

**Review sheet for the LC answers:** `eval/dev/review_e_dev21_longcontext_flashlite31.csv`, same format as the Role C sheets plus `cited_chunk_ids`, my V1 p1 label for comparison, and a `cited_page_supports_claim` column (first pass by Claude Code in `claude_cited_page_supports_claim`). First pass, same partial vs correct rule as 30 Nov: 13 correct, 1 partial, 3 wrong, 3 refused_ok, 1 refused_wrong (RAG V1 p1 with gold pages: 14 / 1 / 1 / 4 / 1). Points to check:
- dev-c-14: wrong version (applies 15/25 to an October 2024 enrolment), although 17/19 was in the prompt;
- dev-c-21: answers from the repealed admission rules 02/18 § 4 (3) ("1 August", change only with written permission; almost word for word the English part, p. 10) and cites 14_25 p. 9, which only has application deadlines: an answer to a no-answer question from a repealed text, with a citation that does not support it;
- dev-c-10: general RStPO registration rule only, the 15/25 override missed;
- dev-c-18: takes the colloquium group duration (§ 28 (6)) for an oral exam;
- dev-c-09 and dev-c-14 cite 15_25 p. 8 for text on p. 9.
LC has every page in the prompt, so these are "passage ignored" and "outdated passage" errors, not retrieval misses. Its fair comparison is RAG in retrieval mode on the final run; the gold-mode practice runs are a ceiling.

**Rubric:** one rubric for every run (CB, V0–V2, V1T, LC and the AI judge), owned by Role D. Proposed to Tales: start from my 30 Nov rule, plus one rule LC needs more than gold mode: citing an older version that says the same thing is fine; following an outdated rule is `wrong`.

**My labels on the LC sheet (1 Dec):** I filled in `your_label`, `cited_page_supports_claim` and `your_note` on all 21 rows; all match the first pass: 13 correct, 1 partial, 3 wrong, 3 refused_ok, 1 refused_wrong. Cited page does not support the claim on 4 answers (dev-c-09, 14, 18, 21), so they count as hallucinations even though dev-c-09's content is right. One note corrected on checking: dev-c-21's second sentence is not invented but taken from 02/18 § 4 (3) (repealed); the first pass had wrongly traced "1 August" to 19/22 (AI error, logged).

**LC vs RAG is like for like on the prompt:** V1's prompt text did not change between p1 and p2; p2 changed only V1D, V1T and V2 (`src/answer/prompts.py`, commit 27f3280). Checked by building V1's full messages (system prompt and passage format, EN and DE) from both versions: identical. So the LC run (V1, recorded as p2) and the RAG V1 run (recorded as p1) use the same instructions; the only difference is the context (all 270 pages vs the gold pages). Same model (gemini-3.1-flash-lite), same 21 questions. On the same questions, LC gets 13 correct vs 14 for RAG V1 with gold pages, but 3 wrong vs 1, at about 100× the input tokens.


**Role C prompt ablation on long context: LC with V2** (`runs/c_dev21p2_longcontext_flashlite31_V2`, my run, not Role E's). Same setup as Angela's LC run (all 270 pages, gemini-3.1-flash-lite, 21 practice questions, `--sleep 60` to stay under the free tier's 250k tokens per minute), only the prompt changed: V2 (p2) instead of V1, so every page header gets an "Applies to:" line and the version/precedence rules are added. Cost: 149,411 input and 73 output tokens per answer (V1: 143,307 / 64; the 270 scope lines and the extra rules add about 6,100 tokens), €0.0335 per answer at €0.2238 / €1.3426 per 1M, median latency 2.3 s.

Review sheet `eval/dev/review_c_dev21p2_longcontext_flashlite31_V2.csv` (same columns as the LC V1 sheet; comparison columns `lc_v1_label` and `rag_v2_p2_label`). First pass by Claude Code, every cited page checked against its text; all 21 labels and notes confirmed by me on 1 Dec:

| Run (21 practice questions, flash-lite) | correct | partial | wrong | refused_ok | refused_wrong | cited page does not support |
|---|---|---|---|---|---|---|
| LC V1 (Role E's run, my labels) | 13 | 1 | 3 | 3 | 1 | 4 |
| LC V2 (my labels) | 14 | 2 | 1 | 3 | 1 | 4 |
| RAG V2 p2, gold pages (my labels) | 14 | 2 | 0 | 4 | 1 | – |

- V2 fixes two of LC V1's three wrong answers, both version/precedence errors: dev-c-14 now picks 17/19 for an October 2024 enrolment, dev-c-10 now applies the 15/25 § 8 (6) automatic registration. dev-c-09's citation is fixed too (p009).
- dev-c-21 still fails: the "repealed" scope line on 02/18 did not stop the model from answering with 02/18 § 4 (3) (1 August, written permission), now cited to 14_25 p. 4 and p. 9.
- New problems: dev-c-07 adds an invented "the examination will be rescheduled" (partial) and cites p030 for a rule on p031; dev-c-17 cites p022 for § 18 (5), (6) on p023.
- Practice set, n = 21, one run: a direction, not a result. The comparison for the business case is still LC vs RAG in retrieval mode on the final 50.

## 2026-12-02

**Integration of the four teammate branches into main** (so the final 50-question run can use the complete data). Done by me; the work itself is the teammates':
- PR #13 (Role D, Tales Thury Vieira Hauache): the frozen 50, the 15 practice questions, `eval/LABELLING_GUIDE.md` (one rubric, merged with my 30 Nov rule), label and agreement scripts, `scripts/check_gold_chunks.py`. Merged.
- PR #14 (Role E, Angela Salapa): the CB guard for `--mode longcontext`, `business/cost_inputs.csv`, her AI-log rows. Merged.
- PR #15 (Role B, Lakshya Garg): `role-b-search` as is: `scripts/build_embeddings.py`, `run_search.py`, `eval_retrieval.py`, his runs and log. Merged without conflicts. Merged before Role A so his `pyproject.toml` / `uv.lock` changes went in without conflicts.
- PR #16 (Role A, Sujay Suhas Gaikwad): his branch `feature/emerging-ai-upload` has an unrelated git history, so I checked out only his files from commit d8aafca (chunks_fixed, chunks_section, processing summary, documents.json, `scripts/process_pdfs.py`, `src/pdf_processing/`, his tests and log), byte-identical, and committed them with him as author. My own commit on top: PyMuPDF (`>=1.24,<2`, his pin) and pytest (dev) as dependencies, `pythonpath = src` for pytest. `check_gold_chunks.py` on both chunk files: 0 gold pages missing (50 frozen + 15 practice). Tests: 42 unittest + 21 Role A pytest, all pass.

**Multi-page chunk safeguard:** Sujay's chunks can span pages (231 of 262 fixed chunks, 486 of 737 section chunks); `page` is only the first page, `pages` lists all. `gold_passages()` in `scripts/run_answers.py` and `scripts/check_gold_chunks.py` (Role D's script, change asked for by me) only looked at `page`, so gold mode could miss a gold page that sits inside a chunk starting on an earlier page. New `chunk_pages()` uses `c.get("pages") or [c["page"]]` (old chunk files without `pages` still work); test `tests/test_gold_pages_multipage.py` (5 tests). Pages covered by at least one chunk: fixed 220 → 270, section 255 → 269. `uv run pytest tests`: 68 passed.

**Retrieval rerun on the 8 documents** with Lakshya's scripts unchanged, bge-m3 via local Ollama (pulled today), reranker `BAAI/bge-reranker-v2-m3`. His earlier 50-question runs (`runs/b_*_fixed`, `runs/b_*_section`) used chunk files with only 4 of the 8 PDFs (no 23_25, 17_19, 14_25, 02_18), hence Recall@5 of 22–32 %; they stay as they are. New runs are named `runs/b_<method>_bgem3_<chunks>_8doc`, embeddings `data/processed/embeddings_bgem3_<chunks>_8doc.npy`. Recall@5 on the 40 answerable frozen questions (28 EN, 12 DE; any gold page in the top-5 chunks' pages):

| Method | section all | section EN | section DE | fixed all | fixed EN | fixed DE | old 4-doc (section / fixed) |
|---|---|---|---|---|---|---|---|
| bm25 | 19/40 (47.5 %) | 8/28 (28.6 %) | 11/12 (91.7 %) | 13/40 (32.5 %) | 6/28 (21.4 %) | 7/12 (58.3 %) | 25.0 % / 22.5 % |
| dense | **27/40 (67.5 %)** | **15/28 (53.6 %)** | 12/12 (100 %) | 22/40 (55.0 %) | 13/28 (46.4 %) | 9/12 (75.0 %) | 32.5 % / 30.0 % |
| hybrid_rrf | 22/40 (55.0 %) | 10/28 (35.7 %) | 12/12 (100 %) | 21/40 (52.5 %) | 9/28 (32.1 %) | 12/12 (100 %) | 30.0 % / 30.0 % |
| hybrid_rrf_rerank | 23/40 (57.5 %) | 11/28 (39.3 %) | 12/12 (100 %) | 23/40 (57.5 %) | 11/28 (39.3 %) | 12/12 (100 %) | not run |

- Best: dense on section chunks. BM25 is weak on English questions and pulls the hybrid below dense alone.
- English Recall@5 is a strict lower bound: gold pages are mostly the binding German pages, and an English question often retrieves the official English translation of the same paragraph, which does not count. Checked: q12's top hit is 14/25 § 3 (2) in English (p. 9, gold p. 4), q17's top hit is RStPO § 21 (1) in English (gold 23_25 p. 24). Whether to add translation pages to `gold_pages` is Role D's call.
- n = 40: one question is 2.5 points; differences of a few questions are within noise.

## 2026-12-03

Merged for teammates: PR #18 (Role D, Tales: practice EN translation pages as gold, T1 human-vs-human agreement, browser labelling tool) and PR #19 (Role E, Angela: final-50 long-context run, 6 sources).

**Final 50-question runs, Priority 1 (core)** on the shared model gemini-3.1-flash-lite (free tier), prompt version p2, top-k 5, `--sleep 4`. Retrieval mode uses Role B's best setup from 2 Dec (`runs/b_dense_bgem3_section_8doc/retrieval.jsonl`, section chunks); gold mode uses `gold_pages` from the frozen `eval/questions.jsonl` (unchanged) on the section chunks. Runs: CB (closed-book, once), V1 / V1T / V2 in gold and in retrieval mode (`runs/c_final50_*`). Costs at Angela's paid-tier prices (EUR 0.2238 / 1.3426 per 1M tokens, `business/cost_inputs.csv`) in `business/run_costs_role_c_final50.csv`.

| Run | Refused, answerable | Refused, no-answer | Answered without citation | Input tok/answer | Output tok/answer | EUR per answer |
|---|---|---|---|---|---|---|
| CB | 0/40 | 0/10 | 50 (by design) | 60 | 53 | 0.000084 |
| V1 retrieval | 9/40 | 10/10 | 0 | 1,904 | 47 | 0.000490 |
| V1T retrieval | 9/40 | 10/10 | 0 | 2,123 | 53 | 0.000547 |
| V2 retrieval | 10/40 | 10/10 | 0 | 2,175 | 60 | 0.000567 |
| V1 gold | 0/40 | 10/10 | 1 (q27) | 2,333 | 55 | 0.000596 |
| V1T gold | 0/40 | 10/10 | 0 | 2,552 | 59 | 0.000650 |
| V2 gold | 0/40 | 10/10 | 0 | 2,656 | 63 | 0.000680 |

- No errors and no invalid citation IDs recorded. All refusals are the fixed sentence; V1T's confidence target (t = 0.75) never triggered a refusal on its own (mean stated confidence 0.72 retrieval, 0.88 gold).
- Retrieval mode refuses 9–10 answerable questions, gold mode none: most likely retrieval misses (dense Recall@5 67.5 %); to be confirmed by the hand labels.
- Free-tier trouble: 503 "high demand" on 2 Dec afternoon (CB needed 11 attempts over ~3 h), then 429 daily quota at 00:33 on 3 Dec during V0 retrieval (31/50). Median latency includes these retries and waits (CB 11.45 s, V2 retrieval 10.45 s), so it is not the model's own speed. The queue was resumed on 3 Dec; answers are cached by (model, prompt hash), so the resumed runs reuse the stored answers (only `run_at` in `config.yaml` is refreshed).
- **Limitation, not fixed (on purpose):** in V1 gold, q27 (German, overall grade) cites `[10_01]` and `[10_02]`, shortened chunk IDs. `parse.py` maps neither to a passage, so `cited_chunk_ids` is empty, but it also does not list them in `invalid_citations`, so the citation check misses this case. The content (0.60 / 0.30 / 0.10) looks right. I leave `parse.py` unchanged so all 12 final runs use exactly the same code; hand grading sees the empty `cited_chunk_ids`. To mention as a limitation in the report.
- `eval/questions.jsonl` unchanged: the EN-translation pages are not added to `gold_pages` (reported as a finding: English Recall@5 is a lower bound).
- Still to run: V0 retrieval (19 left), V0 gold, V1D gold and retrieval, V2 retrieval on fixed chunks.
- Status 18:43: the 7 Priority-1 runs are merged (PR #20) for Role D's blind grading. The queue resumed at 16:01 but V0 retrieval is stuck at 31/50: every attempt since 16:24 failed with 503 "high demand" (overload, not the daily quota). It keeps retrying every ~18 min; if it stops, it restarts at 09:15 on 4 Dec, after the quota reset, same model and settings, from the cached answers. The frozen-50 long-context run is no longer needed from Role C: Angela Salapa (Role E) ran it (`runs/e_final50_longcontext_flashlite31`, PR #19, merged 3 Dec).

**SOURCES.md:** the three corpus links that were "URL pending" (15/25, 14/25, module handbook) now come from Role A's `data/documents.json` (Sujay). Each was downloaded and compared by md5 with the PDF in `document/`: all three identical.

**My contributions to the team, 1–3 Dec** (beyond Role C):
- Reviewed and merged Role E's PR #10 (long-context mode in `run_answers.py`) with test runs; labelled her 21 long-context practice answers with the Role C sheet format (PR #11).
- Integrated all four teammates' branches into main (PRs #13–#16), keeping each person's authorship; Role A's files taken byte-identical from his branch.
- Multi-page chunk safeguard in gold mode and in Role D's gold-page check (asked for, with tests), so gold mode sees every gold page.
- Reran Role B's retrieval on the full 8-document chunks with his scripts unchanged; Recall@5 table that picked dense + section chunks for the final run.
- Merged Role D's PR #18 (practice EN gold pages, human-vs-human agreement, labelling tool) and Role E's PR #19 (final-50 long-context run, 6 sources) on 3 Dec.
- Checked the three missing corpus URLs against our PDFs for `SOURCES.md`.

### Open / next (3 Dec)
- Finish the final runs: V0 retrieval (19 left), V0 gold, V1D gold and retrieval, V2 on fixed chunks; then the full 12-run summary table before committing them.
- Role D: blind grading of the Priority-1 runs (PR #20); then accuracy, hallucination, penalty score, McNemar and calibration (`scripts/calibrate.py` on the V1T runs).
- Report: q27 shortened-citation gap and the EN Recall@5 lower bound as limitations; latency medians include free-tier retries.
- Me: read `src/answer/`, `calibrate.py` and the multi-page safeguard line by line, then clear the "to review line by line" tags.

**Retriever check on non-frozen questions only (3 Dec evening, no LLM calls).** The final runs used dense + section chunks, chosen after seeing the frozen-50 Recall@5: a selection on the test set. To check that choice without the test set, I ran Role B's four methods (Lakshya Garg's `scripts/run_search.py`, unchanged) plus one hypothesis-driven variant on the 15 practice + 21 dev questions (`eval/dev/retrieval_check_dev_practice.jsonl`, 29 answerable: 22 EN, 7 DE; no overlap with the frozen 50). Hypothesis: BM25 pollutes the candidate pool for English questions, so rerank the **dense** top 15 directly. Added as `--method dense_rerank` to `run_search.py` (same cross-encoder `BAAI/bge-reranker-v2-m3`, `rerank_k` 15, `max_length` 512 as Lakshya's `hybrid_rrf_rerank`). Runs: `runs/c_devret29_<method>_<chunks>/`.

| Chunks | Method | All (29) | EN (22) | DE (7) | Dev (17) | Practice (12) |
|---|---|---|---|---|---|---|
| section | bm25 | 34.5 | 13.6 | 100 | 17.6 | 58.3 |
| section | dense | 62.1 | 63.6 | 57.1 | 47.1 | 83.3 |
| section | hybrid_rrf | 51.7 | 36.4 | 100 | 17.6 | 100 |
| section | hybrid_rrf_rerank | 55.2 | 40.9 | 100 | 23.5 | 100 |
| section | **dense_rerank** | **79.3** | **72.7** | **100** | **70.6** | 91.7 |
| fixed | bm25 | 37.9 | 22.7 | 85.7 | 17.6 | 66.7 |
| fixed | dense | 75.9 | 72.7 | 85.7 | 64.7 | 91.7 |
| fixed | hybrid_rrf | 44.8 | 31.8 | 85.7 | 17.6 | 83.3 |
| fixed | hybrid_rrf_rerank | 51.7 | 36.4 | 100 | 23.5 | 91.7 |
| fixed | dense_rerank | 72.4 | 68.2 | 85.7 | 64.7 | 83.3 |

- Recall@5 as in `scripts/eval_retrieval.py` (any gold page in the pages of the top-5 chunks; no-answer skipped). n = 29: one question ≈ 3.4 points; the top three are 1–2 questions apart.
- Selected on dev/practice only: **dense_rerank on section chunks**. Plain dense on section chunks (used for the Priority-1 runs) ranks 4th here, so the earlier choice would not have been the dev winner.
- Practice gold counts the official English translation pages (Role D, PR #18), dev gold lists German pages only, so EN scores are easier on practice; methods with BM25 reach 83–100 % on practice but 17.6–23.5 % on dev.
- The repo version of `dense_rerank` reproduces the scratch run exactly (36/36 identical top-5 on section chunks).

Then ran `dense_rerank` **once** on the frozen 50 (`runs/b_dense_rerank_bgem3_section_8doc/`): Recall@5 **31/40 (77.5 %)**, EN 19/28 (67.9 %), DE 12/12 (100 %), vs dense 27/40 (67.5 %) and hybrid_rrf_rerank 23/40 (57.5 %). Not tuned further.

**Final-50 runs, Priority 2 and 3, on a Tier 1 paid Gemini key (3 Dec, 22:36–22:45).** The free tier stayed at HTTP 503 "high demand" from 16:24 to 19:51 (V0 retrieval stuck at 31/50). I switched `GEMINI_API_KEY` in my local `.env` to a Tier 1 paid key for the **same model** (`gemini-3.1-flash-lite`), same prompts (p2), same settings (temperature 0, top-k 5); only `--sleep` went from 4 to 0.5 s and the runs now store the paid price (EUR 0.2238 / 1.3426 per 1M). The model and prompt are identical, so answers are comparable with the free-tier runs; the free and paid tiers serve the same model. New runs: V0 and V1D in gold and retrieval mode (V0 retrieval: 31 answers from the free-tier cache + 19 new), V2 on fixed chunks (`runs/b_dense_bgem3_fixed_8doc`), and V2 on the new dense_rerank retrieval. Exact amount charged (sum of `cost_eur` over new, uncached calls): **EUR 0.178**.
- All 50/50, no errors. V0 answers every no-answer question (0/10 refused): expected without a refusal rule.
- V2 on dense_rerank refuses 3/40 answerable (V2 on dense: 10/40), in line with the higher Recall@5.
- Citation-parser cases, `parse.py` left unchanged (same reason as q27): q27 again cites `[10_01]` in V0 gold; q42 in V2 fixed cites `[6]` (the prompt's rule number, not a passage); both show as empty `cited_chunk_ids`. In V1D gold, q01 cites `22_25_p022_01` (a typo of 23_25), correctly caught in `invalid_citations`.
- Latency of these 6 runs (median ≈ 1–1.8 s) has no free-tier retry waits, unlike the earlier runs.
- `business/run_costs_role_c_final50.csv` regenerated with all 13 Role C final-50 runs (EUR 0.2238 / 1.3426) for Role E.

**Frozen-50 diagnostics (3 Dec, late; automated counts only, no labels, no API calls).**
- *Translation hits among the 9 strict misses of `runs/b_dense_rerank_bgem3_section_8doc`* (checked against the chunk text): q16 (15/25 § 8 (7), English text: withdraw "within the first 14 days"), q17 (RStPO § 21 (1), English: appeal "within six weeks"), q37 (RStPO § 17 (7), English: grades announced "no later than three weeks"), q41 (15/25 and 17/19 § 8, English: re-registering "automatically registers") retrieved the official English translation of the gold paragraph; 17/19 and 15/25 carry their English version at the back of the same PDF. q08 is partial: it retrieved 17/19 § 13 in English (the 2019 "exclusively in English" rule) but not the 19/22 amendment that changes it. Real misses: q07, q31, q32 (the diploma supplements state the language, but not on a gold page), q48. Recall@5: strict **31/40 (77.5 %)**; counting full translation hits **35/40 (87.5 %)**, EN 23/28 (82.1 %); also counting the partial q08 **36/40 (90.0 %)**, EN 24/28 (85.7 %); DE 12/12 in all cases. `gold_pages` stays frozen; this is reported next to the strict number.
- *V2 on dense vs V2 on dense_rerank (retrieval mode):* 7 questions went from refused to answered, none the other way. q13, q34, q42: the gold page entered the top 5 with reranking. q16: answered from the 15/25 English translation (a translation hit, still a strict miss). q38, q40, q43: the gold page was already in the top 5 and moved up. Still refused in both: q31, q36, q48. Slide example: q42 (which rules win, 2019 MPMD vs general rules): found only after reranking, then answered.
- *V1T stated confidence:* every value is 0 % or 100 %, nothing in between. Gold: 44 at 100 %, 6 at 0 %; all 40 answers at 100 %; refusals mean 0.40, 4 of 10 refusals stated ≥ 75 %. Retrieval: 36 at 100 %, 14 at 0 %; all 31 answers at 100 %; 5 of 19 refusals stated ≥ 75 %. So the calibration analysis will be degenerate: every answer sits in the 100 % bin and Brier = 1 − accuracy on answered items; and the model breaks its own rule (refusing while 100 % confident). The earlier means (0.88 / 0.72) mixed answers and refusals; correct figures are above. Prompting for a confidence target did not produce graded confidence on this model.
- *Blind sheet check:* `scripts/labels.py sheet` (Role D, unchanged) on the 9 core runs (CB; V1, V1T, V2 gold and dense; V2 dense_rerank; Angela's LC V1) gives 450 rows. `--chunks` takes one file, but LC cites page-fixture ids (`23_25_p022`) and Role C runs cite section ids (`23_25_p022_01`); the two files share no ids, so a concatenated chunk file shows cited text for all 450 (0 missing). Two points for Tales: a two-line multi-file `--chunks`, and the visible id format lets a grader recognise LC answers (blinding leak). Sheet kept local and untracked until he decides.

**Blind grading sheets for the final 50, split three ways (3 Dec, late).** Two changes to Role D's `scripts/labels.py` (Tales Thury Vieira Hauache's script), asked for by me so Tales, Angela and I can grade in parallel: `--chunks` takes several files (merged by id; one file or none works as before), and the sheet no longer shows anything that reveals the variant: cited text is headed only `doc pN` (no chunk id, no section), and the answer column is the raw answer with every `[chunk_id]` written as `[doc pN]` instead of `answer_for_student`, whose section headings exist only for section chunks. Without this, Angela's LC answers (page ids `23_25_p022`, no sections) were recognisable next to the RAG runs (`23_25_p022_01`, with §). Tests: `tests/test_labels.py` (6). One 450-row shuffled sheet over the 9 core runs (CB; V1, V1T, V2 gold and dense; V2 dense_rerank; LC V1), split into three non-overlapping 150-row folders `eval/final50_grading/{chang,tales,angela}/`, each with its own `label_key.csv` for `labels.py collect`. Re-split the same sheet (same seed, same order) into five 90-row folders so all five teammates can grade: `eval/final50_grading/{chang,tales,angela,sujay,lakshya}/` (items i001–i090, i091–i180, i181–i270, i271–i360, i361–i450). Keys and labels not opened. Remaining tell: LC's cited text is a whole page (~2,100 characters median) while RAG chunks are shorter (~470); CB never cites.

## 2026-12-04

**Final-50 blind grading done: 450/450 human labels.** Five teammates, 90 rows each, on the 9 core runs (CB; V1, V1T, V2 in gold and dense mode; V2 dense_rerank; Angela's LC). I graded my 90 (i001–i090) myself, without AI. Collected with Role D's `scripts/labels.py collect` (unchanged, no label changes): mine, Angela's, Lakshya's (PR #28) and Sujay's (today); Tales collected his own (PR #27).

**Cross-grader consistency.** The batches do not overlap by design, but identical answers (same question, answer and cited text) from different runs landed in different batches: 37 answers, 166 cross-grader pairs (4 graders, before Sujay). Agreement 99.4 % (5-class κ = 0.987), one disagreement: my i083 (q15, V1T gold) `partial`/`no` vs Tales's i132 `correct`/`yes` for the same answer. I had been too strict and relabelled mine `correct`/`yes` (PR #29); after that 100 %. Limit: 19 of the 37 shared answers are refusals (133 of the 166 pairs), and the rest are mostly simple questions, so this is a consistency check, not a reliability estimate. No extra double-grading was done.

**Results** (`scripts/final50_report.py`, standard library; writes `runs/<exp>/labels_human.csv` for the 9 runs, `eval/final50_grading/labels_human_all450.csv`, `summary_final50.csv`, `mcnemar_final50.csv`). Definitions from `eval/LABELLING_GUIDE.md`: accuracy = `correct` / 50; hallucination = `wrong` or support `no`; penalty +1 / 0 / −3. 95 % Wilson ranges.

| Run | correct | partial | wrong | refused_ok | refused_wrong | Accuracy (95 %) | Hallucination (95 %) | Penalty / q |
|---|---|---|---|---|---|---|---|---|
| CB (no passages) | 18 | 7 | 24 | 1 | 0 | 36 % [24–50] | 98 % [90–100] | −1.08 |
| V1 gold | 38 | 1 | 1 | 10 | 0 | 76 % [63–86] | 4 % [1–13] | +0.70 |
| V1T gold | 39 | 0 | 1 | 10 | 0 | 78 % [65–87] | 2 % [0–10] | +0.72 |
| V2 gold | 38 | 1 | 1 | 10 | 0 | 76 % [63–86] | 6 % [2–16] | +0.70 |
| V1 dense | 29 | 1 | 1 | 10 | 9 | 58 % [44–71] | 2 % [0–10] | +0.52 |
| V1T dense | 29 | 0 | 2 | 10 | 9 | 58 % [44–71] | 4 % [1–13] | +0.46 |
| V2 dense | 27 | 1 | 2 | 10 | 10 | 54 % [40–67] | 4 % [1–13] | +0.42 |
| V2 dense_rerank | 33 | 2 | 2 | 10 | 3 | 66 % [52–78] | 8 % [3–19] | +0.54 |
| LC (all pages) | 37 | 2 | 1 | 10 | 0 | 74 % [60–84] | 8 % [3–19] | +0.68 |

Paired McNemar (exact, two-sided; four comparisons chosen by me, eight tests in all, no correction for multiple tests):

| A vs B | Correct (A vs B, only A / only B) | p | Hallucination (A vs B, only A / only B) | p |
|---|---|---|---|---|
| V2 dense_rerank vs CB | 33 vs 18 (18 / 3) | 0.0015 | 4 vs 49 (0 / 45) | < 0.0001 |
| V2 dense_rerank vs V2 dense | 33 vs 27 (9 / 3) | 0.146 | 4 vs 2 (4 / 2) | 0.688 |
| V2 dense_rerank vs LC | 33 vs 37 (3 / 7) | 0.344 | 4 vs 4 (3 / 3) | 1.000 |
| V2 gold vs V2 dense_rerank | 38 vs 33 (6 / 1) | 0.125 | 3 vs 4 (3 / 4) | 1.000 |

- Grounding is the only clear effect: against closed-book, V2 dense_rerank doubles the correct answers and removes 45 of 49 hallucinations; CB answers every no-answer question (9 of 10 `wrong`).
- CB has two different numbers; report both. **Factually wrong: 24/50 (48 %)**, label `wrong`. **Ungrounded (hallucination by our definition): 49/50 (98 %)**, because CB cites nothing and the guide's step 3 says "cites nothing → `no`"; only the one `refused_ok` is not counted. So CB's 98 % is mostly "no source", not "false": of the 49, 18 are `correct` and 7 `partial` in content.
- *Fix after the merge (PR #30):* I had marked support `yes` on 8 of my 10 CB rows (i001, i002, i025, i032, i033, i042, i055, i056: the claims were true, but nothing was cited). The other four graders had `no` on all 39 of their non-refused CB rows. Changed only the support column on those 8 rows to `no` (note "closed-book, no citation" where the note was empty; labels unchanged), re-ran `labels.py collect` and `scripts/final50_report.py`. CB hallucination 42 → 49; nothing else changed. The identical-answer consistency check could not catch this, because CB answers never match another run's answer. I found it in my own audit of the support column per grader and run: on CB I was the only lenient grader of five.
- Reranking, long context and gold passages are all within noise of V2 dense_rerank at n = 50. Direction: dense_rerank recovers answers that plain dense refused (refused_wrong 10 → 3), LC and gold are 4–5 correct answers ahead.
- All runs with passages refuse all 10 no-answer questions (`refused_ok` 10/10).

**Calibration (`scripts/calibrate.py`, V1T, t = 0.75, partial = 0).**

| Run | Answered | Brier | Reference Brier | ECE | Bins | Refused while stating ≥ t |
|---|---|---|---|---|---|---|
| V1T gold | 40/50 | 0.025 | 0.0244 | 0.025 | 0.90–1.00: n = 40, confidence 100 %, correct 98 % | q09, q29, q45, q50 |
| V1T dense | 31/50 | 0.0645 | 0.0604 | 0.0645 | 0.90–1.00: n = 31, confidence 100 %, correct 94 % | q20, q29, q34, q45, q49 |

- Degenerate, as expected from the 3 Dec diagnostics: every answer states 100 %, so there is one bin and Brier = ECE = 1 − accuracy on answered items. Brier is slightly worse than the reference (always stating the accuracy), so the stated confidence carries no information. No answer below t; 4 and 5 refusals stated ≥ t (the model breaks its own rule). Low Brier here comes from high accuracy on answered questions, not from calibration.
- For the report: the confidence-target prompt worked as a refusal rule, not as a calibrated confidence on this model.

**V2 support = `no` caused by the scope line (labels unchanged).** Lakshya labelled three V2 answers `correct` with support `no` because a date was not on the cited page: q32 and q34 (V2 dense_rerank), q41 (V2 gold); q08 in V2 gold (`partial`, same note) is a fourth case. Each date comes from V2's "Applies to:" scope line in the passage header (`DOC_INFO` in `src/answer/prompts.py`: "enrolled from 1 April 2026", "since winter semester 2020/21", "repealed with effect from 30 November 2025"), which the model sees but the blind sheet does not show (cited text is the page text only). So the labels follow the guide correctly; the claim is supported by our own document metadata, not by the regulation text. Sensitivity, not replacing the human labels: counting these as supported, hallucinations drop to 2/50 for V2 dense_rerank (q07, q35) and 1/50 for V2 gold (q17). Report both: the metadata line is a design choice whose claims a student cannot check on the cited page.

### Open / next (4 Dec)
- Role D: `eval/results.csv` (Tales) can take its numbers from `summary_final50.csv`; Role E: € per answer from `business/run_costs_role_c_final50.csv`.
- Report: degenerate calibration, scope-line support cases, McNemar without multiple-test correction, the consistency check's limit.
- Me: still read `src/answer/`, `calibrate.py`, `dense_rerank` and the labels.py changes line by line.

## 2026-12-07

**What I did**
- Read the generated code line by line (`src/answer/`, `calibrate.py`, the multi-page safeguard, `dense_rerank`, the `labels.py` changes) and cleared the "to review line by line" tags in my `AI_USE_LOG.md` rows; confirmed my 13 rows in `SOURCES.md`.
- Contribution map (`docs/contribution_map.html`, `CONTRIBUTION_MAP.pdf`): checked every row against git, PRs, work logs and the deck's speaker notes. Corrected the first draft: Tales's AI judge was run (PR #37), Angela's AI Act memo is in the repo, backup slides added.
- Merged PR #37 (Tales, AI judge) after review; `AI_USE_LOG.md` conflict with #36 resolved by keeping both rows.
- Deck: slide 10 rewritten as three plain-language lessons (confidence always 100 %, first vs final search 54 → 66 %, long context ≈ 50× the cost); slides 11, 13, 14, 15 filled from Tales's judge results, Angela's cost rows and memo, and Tales's log.

- The team then edited the deck by hand in Google Slides (slides 2, 3, 7, 9, 10, 11, 13, 14, 15): plainer wording, slide 10 card 2 back to "10 to 3" wrongly refused questions, owners' names on the pipeline (slide 7), Angela's business case and AI Act wording, Sujay's and Tales's AI-use rows, and all 450 labels declared as written without AI. `presentation/build_deck.py` aligned to that version so a rebuild gives the same slides; the Google Slides export is the slides PDF.

**Still open**
- Sujay's row in `AI_USE_LOG.md` (slide 15 already names Claude Code and the chunker error).
