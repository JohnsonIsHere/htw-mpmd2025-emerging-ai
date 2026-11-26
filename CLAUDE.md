# CLAUDE.md — HTW Regulations Assistant (MPMD 3.4 case study)

Guidance for Claude Code (and any other coding assistant) working in this repo. Shared by the whole team. The team hub is `Regulations Assistant Hub.html`; when this file and the hub disagree, ask before acting.

**Working language is English.** The team, the programme and all work (code, docs, demo, slides, reports, commit messages) are in English. German appears only where the legal source is German: some test questions are asked in German to test retrieval over the binding German texts, and quotes from the regulations stay in the original German (with an English gloss in anything students or the team read).

## What we are building

A RAG assistant that answers HTW Berlin exam-rule questions for MPMD students (asked in English or German), **only** from the official regulations, with document + § + page for every claim, and says "not in the documents" when it cannot know. The actual deliverable is the **measurement**: accuracy, hallucination rate, refusal quality and cost per answer on a frozen test set of 50 questions, compared against simpler baselines.

Course: MPMD 3.4 Emerging Technologies and AI, team of 5. Lecturer: Thilo Hofmeister. Key dates (updated verbally by the lecturer; they supersede both the hub's 28 Nov and the "24 h before the block" rule in the course brief): **30 Nov** Q&A session with Thilo; **7 Dec** group presentation **and** all deliverables (slides PDF, 3-page reports, contribution map, repo, source list). No class in the week of 23 Nov.

The course brief (`document/Course_Materials/Emerging_AI_Showcase.pdf`) lists our project almost verbatim as an example topic: "a retrieval assistant over a real document base with a fifty-item evaluation set and a hallucination measurement". Block 5 (Evidence) explicitly asks how **hallucination or calibration** is handled. Each person is graded on their own 3-page report and a 15-minute talk about *their* part, so authorship must stay visible.

## Roles (one part each, each tests ≥ 2 variants)

| Role | Member | Owns | Experiment |
|---|---|---|---|
| A · Data | Sujay Suhas Gaikwad | PDF parsing, cleaning, chunking → `data/processed/chunks.jsonl` | fixed-length vs section-based chunks |
| B · Search | Lakshya Garg | BM25, embeddings, hybrid fusion, reranking; README + repo structure | BM25 vs dense vs hybrid vs hybrid+rerank; EN vs DE questions |
| **C · Answers** | Chang Hsuan Yang | prompts, citation format, refusal / abstention rule, confidence + calibration | closed-book vs grounded; refusal rules; confidence target (Kalai et al.) and calibration |
| D · Testing | Tales Thury Vieira Hauache | 50 frozen questions, scoring, hand labels, LLM judge; AI-use log, contribution map | LLM judge vs human labels |
| E · Business & law | Angela Salapa | maturity/hype, cost, EU AI Act, long-context baseline; SOURCES list, slides | all docs in prompt vs RAG: accuracy and € per answer |

The repo owner, Chang Hsuan Yang, works as **Role C (Answers)**. When helping them, the code in scope is the generation step: `src/answer/` (or equivalent), prompt templates, citation parsing, abstention logic, and their runs under `runs/`. Do not rewrite other roles' modules without being asked; propose changes instead.

## LLM / model policy

- **Individual work:** every teammate picks their own model (any provider, local or cloud) for their own development and experiments. Never hard-code a provider, model ID, or API key.
- **Final run:** all numbers that go into slides and reports come from one shared run on a **free-tier cloud LLM** agreed by the team (candidates discussed: Grok free tier, Gemini Flash). Until the team names it, treat it as a config value.
- Therefore: the LLM call sits behind one small function (e.g. `llm.generate(prompt, **params) -> (text, tokens_in, tokens_out)`), and provider, model, temperature, max tokens and base URL come from `runs/<exp>/config.yaml` or environment variables.
- Keys live in `.env` (git-ignored). Never commit keys, never print them in logs.
- Log `tokens_in`, `tokens_out` and `cost_eur` for every answer, even when the free tier makes the cost 0 — Role E converts tokens to € with a paid-tier price for the business case.
- Free tiers have rate limits: add retry with backoff and cache responses by `(model, prompt hash)` so a rerun does not burn quota.
- Use temperature 0 (or the lowest the provider allows) for evaluation runs.

## Corpus (`document/`)

Only the German texts are legally binding; the English RStPO is an official translation used to test EN vs DE retrieval.

| File | Document | Lang | In force / applies to | Printed page = PDF page + |
|---|---|---|---|---|
| `23_25.pdf` | RStPO Ba/Ma (general exam rules), 10 Jun 2024 & 14 Jul 2025 | DE | current | 226 |
| `RStPO_23_25_EN.pdf` | same, English translation | EN | non-binding | own numbering |
| `15_25.pdf` | StPO MPMD 2024 (4 Dec 2024) | DE | students enrolled from **1 Apr 2026** (SS 2026) | 118 |
| `17_19.pdf` | StPO MPMD 2019 (1 Jul 2019) | DE | cohorts enrolled before SS 2026 | 328 |
| `19_22.pdf` | 1st amendment to StPO 2019 (16 Aug 2022), DE + EN | DE/EN | students enrolled since WS 2020/21 | 310 |
| `14_25.pdf` | Admission rules MPMD 2024 (4 Dec 2024) | DE | applicants enrolled from 1 Apr 2026 | 106 |
| `02_18_Zulassungsordnung.pdf` | Admission rules MPMD 2017 (AMBl. 02/18) | DE | repealed with effect from 30 Nov 2025 (14/25 § 9) | — |
| `module_handbook_mpmd_2024.pdf` | Module handbook | EN | descriptive, not a regulation | — |

Notes:
- The `… (1).pdf` files are byte-identical duplicates (md5 checked). Index each document once.
- **Precedence:** programme StPO beats RStPO where it deviates (StPO § 2). Newer version beats older for the cohort it applies to. An amendment changes only the paragraphs it names.
- Typical trap: answering from an outdated text (e.g. 17/19 § 13 "English only" certificates, changed by 19/22; 17/19 "20, max 25 places" vs 15/25 "40 places"; RStPO master weighting 0.75/0.25 vs MPMD 0.60/0.30/0.10).
- Page numbers in eval data are **PDF page numbers** (1-based). Put the printed page in `notes` when useful.
- Open question from the hub: do our students fall under MPMD or eMPMD rules? Don't assume.

## Repo layout and file formats

```
Full guide with examples: docs/HANDOVERS.md (each format has a *.example file)
data/documents.json          {doc, title, ambl, lang, binding, applies_to, in_force, url, printed_page_offset}
data/processed/chunks.jsonl   {chunk_id, doc, version, page, section, text, lang}
                              chunk_id = <doc>_p<page:03d>_<nn:02d>, e.g. 23_25_p022_03
eval/questions.jsonl          {qid, question, lang, type, gold_answer, gold_pages, gold_section, author, frozen}
                              gold_pages = [[doc, pdf_page], ...]: pages, not chunk ids, so chunking can change
eval/drafts/                  per-person question drafts before they are merged
data/processed/embeddings_<model>.npy  one normalised vector per chunk (+ .ids.json, same order); no vector DB, numpy only
runs/<exp>/retrieval.jsonl    {qid, query, method, ranked_chunk_ids, scores}
runs/<exp>/answers.jsonl      {qid, answer, cited_chunk_ids, abstained, tokens_in, tokens_out, cost_eur}
runs/<exp>/labels.csv         qid, variant, label, cited_page_supports_claim, note, labelled_by
runs/<exp>/config.yaml        every setting needed to rerun
eval/results.csv              one row per experiment (accuracy, CI, hallucination, penalty, Brier, cost, latency, recall@5)
business/cost_inputs.csv      item, value, unit, source, source_grade, checked_on, checked_by
logs/<name>.md                personal diary: what you tried, what failed, what changed
SOURCES.md                    every source, graded A/B/C
AI_USE_LOG.md                 every use of an AI tool (incl. Claude Code)
```

Stack: **Python 3.12 for everyone** (pinned in `.python-version` / `pyproject.toml`, managed with `uv`; add packages with `uv add` and commit `uv.lock`), PyMuPDF or Docling, `rank_bm25`, a multilingual embedding model + reranker, FAISS or numpy, one LLM API wrapper. **No heavy framework** (no LangChain/LlamaIndex): every line must be explainable in the oral exam.

## Answer behaviour (Role C contract)

- Answer only from retrieved passages. No outside knowledge about HTW, Berlin law or "usual" university rules.
- Every factual sentence cites `[doc, § x (y), p. N]` mapped to a `chunk_id`; `cited_chunk_ids` must be a subset of the retrieved IDs.
- When rules differ by cohort or version, say which version applies and why (enrolment date, amendment scope).
- Abstain with a fixed, machine-detectable phrase (set `abstained: true`), e.g. EN "This is not in the regulations I have." / DE "Das steht nicht in den vorliegenden Ordnungen." and point to the programme office. Also abstain on near misses: the topic exists but the asked fact (amount, name, date) does not.
- Answer in the language of the question; quote German legal terms in German where they matter (e.g. *Nachteilsausgleich*, *Freiversuch*).
- Keep answers to one to three sentences plus citations.
- Don't show students a raw confidence number (lecture 06, "UX for uncertainty": an uncalibrated number misleads). Show the evidence and what the system did not see instead.

### Role C variants (`src/answer/prompts.py`)

| Variant | What changes | Why (lecture link) |
|---|---|---|
| CB | closed-book: no passages | repeats the "with vs without retrieval" comparison (lecture 05, Magesh et al.) on our data |
| V0 | grounded, cite passages, no refusal rule | baseline |
| V1 | V0 + strict citations + fixed refusal sentence, incl. near misses | abstention |
| V1D | V1 + conditional answers: when a passage names a condition or who decides, say so, quoting those words with a citation; never "it depends" without a quote | added after the first dev run (laptop question). First result on qwen2.5:3b negative: no quoted conditions, 2 regressions; retest on the shared model |
| V1T | V1 + confidence target t: answer only if ≥ t confident; model states `Confidence: NN%` | Kalai et al. 2025: grading that rewards guessing causes hallucination; gives calibration data for block 5 |
| V2 | V1 + scope line per passage + version/precedence rules | the "hard part" of the AI task: which rule version applies |

Prompt texts are versioned (`PROMPT_VERSION` and its history in `prompts.py`; every run's `config.yaml` records it). Tune only on the practice questions.

Optional if time: a self-check pass (second call verifies each claim against its cited passage; "RAG 2.0" self-correcting pattern, lecture 04), at roughly double the cost. Run every variant in **gold mode** (gold passages: answer-step errors only) and **retrieval mode** (adds retrieval errors), and classify failures with lecture 05's four causes: retrieval miss, passage ignored, outdated passage, citation does not support the claim.

Scoring next to plain accuracy: **penalty score** with the same t, +1 correct, 0 refusal, −t/(1−t) wrong, so refusing is not punished like a wrong answer. Calibration for V1T: Brier score and a coarse reliability diagram (n = 50, few bins: state this as a limit). Track pass rate, cost and latency together.

## Evaluation rules (do not break these)

- Test set: 50 questions = 30 simple, 10 tricky, 10 no-answer; ~15 in German; each person writes 10 (8 answerable, 2 not).
- **Never tune prompts, chunking or retrieval on the 50 frozen questions.** Use the 15 practice questions for tuning.
- Hallucination = claim not supported by the cited source, an outdated rule, or an answer to a no-answer question.
- Report rates with 95 % intervals (n = 50 is small). To compare two variants on the same questions, use a paired test (McNemar) rather than checking whether intervals overlap.
- Lecture 05 ("build your own eval") recommends real user questions and a 40 dev / 10 held-out split. Our set is written by the team (MPMD students themselves) with 15 separate practice questions for tuning; state this as a design choice and a limit.
- The AI judge must never be the model under test; give it the gold answer as reference plus a rubric.
- Every reported number must trace back to a saved `runs/<exp>/` folder.

## Working conventions

- Commit your own work under your own git identity; small commits with clear messages. The professor maps contributions from git history.
- Course rules for coding agents (lecture 06, "Rules for the case study"): agents work on a branch, never directly on `main`; every pull request gets a review with a person's name on it; a person reads every diff and can explain any line; check that every new dependency exists and is what it claims to be.
- Keep prompts and specs in the repo next to the code (prompts live in `src/answer/prompts.py`).
- The AI-use slide must name **one thing the AI got wrong**: note such cases in your diary as they happen.
- When Claude Code writes code for someone, keep it short and readable, explain non-obvious lines, and remind them to log it in `AI_USE_LOG.md`.
- Don't add dependencies or frameworks without a one-line reason in the PR/commit.
- Before citing any external source in reports or slides, open and verify it; record it in `SOURCES.md`.
