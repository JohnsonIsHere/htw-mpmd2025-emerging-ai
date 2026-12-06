# Work log: Tales Thury Vieira Hauache (Role D · Testing and Evaluation)

One entry per working day. What I built, what I tried, what failed and what I changed, with pointers to files and runs.
DRAFT written with Claude on 4 Dec 2026 from my chat history and the git history. Dates before 2 Dec to be checked by me.

---

## 2026-11-16 to 2026-11-30 (check dates)

**What I did**
- Picked Role D (Testing) in the team plan and read the case study brief and the regulation PDFs.
- Drafted test questions from the PDFs and moved them to the team's document base (8 documents in `data/documents.json`).
- Collected the team's question drafts (Johnson, Chang and mine) for the frozen 50.

**What failed / what I changed**
- My first drafts used PDFs outside the team corpus and an old RStPO (2013). I rewrote them on the 8 team documents.
- Some draft questions were in German and some in English. I kept both languages on purpose, because students ask in both and the binding rules are in German.

**AI use**
- Claude (claude.ai) drafted questions from the PDFs and explained the RAG pipeline to me. I chose the questions and checked the pages.

---

## 2026-12-01

**What I did**
- Turned Johnson's grading rubric into `eval/LABELLING_GUIDE.md`: persona, five labels, the "does the cited page support it" column, one definition of hallucination, penalty +1 / 0 / −3.
- Started `docs/role_D_decisions.md` with the reason for each method and the lecture slide behind it.

**Why I chose this**
- Without no-answer items and a penalty for wrong answers, a system that always guesses looks best (L05 slide 27). Gold pages instead of chunk ids, so the test set does not depend on how Role A cuts the text.

**AI use**
- Claude drafted the guide and the decisions file from the rubric and lectures 04 and 05. I decided the persona and the tie-break rules.

---

## 2026-12-02

**What I did**
- `eval/questions.jsonl` (50 frozen) and `eval/practice.jsonl` (15) built by `scripts/build_questions.py` and `scripts/build_practice.py`. Gold pages are found by text anchors, and the script stops if an anchor is not on exactly one page. Merged as PR #13.
- Added the official English translation pages to the practice gold pages (PR #18). The frozen 50 stay unchanged.
- `scripts/labels.py` (`sheet` and `collect`) and `scripts/agreement.py`, standard library only.
- T1, human vs human on 30 dev answers: I labelled blind and compared with Chang and with Claude's first pass (`eval/judge/t1_human_vs_human/`).

**What I tried and what came out**
- Me vs Chang 83.3 % agreement, kappa 0.71. Me vs Claude 80.0 %, kappa 0.67. Chang vs Claude about 97 %.
- Chang reviewed Claude's first-pass labels, so he started from them. That explains the 97 % (anchoring), and it is why the final grading was blind.

**What failed / what I changed**
- The first `labels.py` used openpyxl, against the team rule of no extra dependencies. Rewritten to CSV plus a small browser tool, because labelling in Excel was too slow for me.
- The cited text was cut at 1,500 characters and hid the paragraph that mattered. Raised to 6,000.
- A `git add eval docs scripts` would have included teammates' files (line-ending changes). Since then I add files by name.
- I removed a subset analysis from T1 to keep it simple, and kept my original labels.

**AI use**
- Claude wrote the scripts from my spec and gave me the git commands. Labels in T1 are mine.

---

## 2026-12-03

**What I did**
- Pulled main with Chang's changes to `labels.py` (multi-file chunks, variant-blind sheet) and the 450-row blind sheet split into five batches of 90.
- Team meeting on the final grading.

**Blocked by / next**
- Review Chang's changes to my `labels.py`.

---

## 2026-12-04

**What I did**
- Labelled my 90-row blind batch (`eval/final50_grading/tales/`, items i091 to i180) in the browser tool and collected it with `labels.py collect`. 57 correct, 7 wrong, 17 refused_ok, 9 refused_wrong, 0 partial.
- `scripts/build_results.py` writes `eval/results.csv` (one row per graded run) from Chang's `summary_final50.csv`, the answer files, Role C's calibration and prices, and Role B's Recall@5.
- First outline of my individual report.

**What I tried and what came out**
- Closed book 36 % accuracy and 84 % hallucination. RAG with retrieval (V2 dense_rerank) 66 % and 8 %. Long context 74 % and 8 %, at about 51 times the cost per answer.

**What failed / what I changed**
- In my batch the main error type was the right page of the wrong version (i139 uses the 2018 intake rule, i167 the 2019 certificate rule without the 2022 amendment).
- After a format check, four of my rows broke a guide rule (i095 no citation marked as supported, i170 an invented answer marked refused_ok, i139 and i167 support column). I fixed i095 and i170 myself and kept i139 and i167 as I had them. One note (i095) had a citation copied from another item; Claude corrected it before the collect step.

**AI use**
- Claude translated the German questions, answers and cited text into Portuguese, explained the guide rules, and wrote note texts with the gold page reference when I gave it the gold pages. Labels were chosen by me. Claude checked the finished file against the guide rules and pointed out the four rows above, without proposing a label for any item. `build_results.py` generated from my spec.

**Blocked by / next**
- AI judge: needs an API key for a model that is not Gemini.
- Evaluation slides for 7 Dec.

---

## 2026-12-05 to 2026-12-06

**What I did**
- `eval/results.csv` merged (PR #32); Chang rebuilt it with my `build_results.py` after his closed-book support fix (CB hallucination 84 % → 98 %).
- AI judge on all 450 final answers: `scripts/judge.py` with Qwen2.5 7B run locally through Ollama (a different model family from Gemini), same labelling guide, gold answer given, version hidden. Output and comparison in `eval/judge/final50_ai_qwen_ref/` (`agreement.py`, unchanged).
- Evaluation slides 11, 12, 15, 16 checked against `eval/results.csv`; individual report drafted.

**What I tried and what came out**
- Judge vs the 450 human labels: 71.3 % agreement, κ 0.52, against 83.3 % (κ 0.71) between two humans. Correct vs not: 81.8 %, κ 0.63.
- The judge is stricter (its accuracy is 6 to 16 points below the human one in every run) but keeps the broad order of the runs.
- Main blind spot: wrong refusals. Humans marked 31, the judge 2.

**What failed / what I changed**
- First try with the Mistral API: the large model is not on the free plan, then a billing error. I also pasted two API keys into the chat by mistake and deleted them. Switched to a local model, so no key is needed.
- The 450 judgements took about 3.7 hours on my laptop (CPU only).

**AI use today**
- Claude wrote `judge.py` (Mistral and Ollama options) from my spec and ran the agreement; I chose the local model and ran it.

**Blocked by / next**
- A larger judge model and a run without the gold answer, if time allows.
