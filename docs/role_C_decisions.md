# Role C (Answers) · why each method

Owner: Chang Hsuan Yang. One entry per decision: what we did, why, what we did not do, and where it comes from in the lectures.
Slide numbers refer to the course decks: L04 = Emerging Tasks of AI, L05 = Frontier Models and Reliability, L06 = AI in Practice and Society (slide number in the PDF, page number of the full deck in brackets).

## 1 · Six prompt variants (a controlled ladder)

### 1.1 Closed-book baseline (`CB`) alongside grounded RAG (`V0–V2`)
- **What.** Every experiment runs `CB` (question only, no documents) once on the same model and question set.
- **Why.** Without a closed-book baseline we cannot measure how much grounding actually cuts hallucination on HTW-specific exam rules.
- **Not done.** Running `CB` twice for gold and retrieval modes: `CB` drops all passages (`src/answer/pipeline.py`), so one run serves both tables.
- **Lecture.** L05 slide 26 (p. 189), hallucination from next-token prediction. L05 slide 29 (p. 192), legal QA comparison of GPT-4 without retrieval (43% hallucination) against RAG tools (17% and 33%).

### 1.2 Strict grounding, inline citations and a fixed refusal phrase (`V1` vs. `V0`)
- **What.** `V0` gives passages with a basic instruction; `V1` adds "use only the passages, cite `[chunk_id]` on every claim, and reply with one fixed refusal sentence when the passages do not answer the question."
- **Why.** Comparing `V0` against `V1` measures the real effect of strict citation and abstention rules. A fixed refusal phrase makes abstention unambiguous for both students and automated checks (`src/answer/parse.py`).
- **Not done.** Relying only on soft refusals; models phrase refusals inconsistently and sometimes mix a refusal with a guess.
- **Lecture.** L05 slide 27 (p. 190), why models guess unless abstention is explicitly permitted. L05 slide 29 (p. 192), "log how often the system says 'not in my sources', and how often it should have."

### 1.3 Conditional "it depends" answers with a verbatim quote (`V1D`)
- **What.** `V1D` tells the model that when a rule leaves a decision to the examiner or depends on a condition (such as permitted exam aids), it should say "it depends" and quote the exact clause.
- **Why.** Strict `V1` refused valid conditional questions like `dev-c-08` ("Can I bring my laptop to a written exam?") because the word "laptop" is not in the regulations even though RStPO § 13 (1) states that the examiner announces permitted aids.
- **Not done.** Letting the model answer "it depends" without a quote, which encourages vague hedging instead of pointing to the real rule.
- **Lecture.** L05 slide 29 (p. 192), grounding claims in cited source text. L06 slide 13 (p. 212), automation bias when users receive plausible but unverified advice.

### 1.4 Confidence target `t = 0.75` and stated confidence (`V1T`)
- **What.** `V1T` tells the model to answer only if at least 75% sure (a wrong answer costs `t / (1 - t) = 3` points) and to end every reply with `Confidence: NN%`.
- **Why.** Tests directly whether prompting with an explicit penalty rule improves abstention and whether verbal confidence is calibrated on legal QA.
- **Not done.** Letting the threshold replace the fixed refusal rule; `parse.py` records both, and in practice `t = 0.75` never triggered a refusal on its own on `gemini-3.1-flash-lite`.
- **Lecture.** L05 slide 27 (p. 190), Kalai et al. penalty rule ("let a wrong answer cost `t / (1 - t)` points"). L05 slide 28 (p. 191), calibration. L05 slide 30 (p. 193), proper scoring rules.

### 1.5 Document scope headers and legal precedence rules (`V2`)
- **What.** `V2` adds an `Applies to:` metadata header to every passage (binding status, cohort dates, repealed status) plus explicit legal precedence rules: programme StPO (`15/25`, `17/19`) overrides general RStPO (`23/25`), newer amendments (`19/22`) modify older rules, and repealed texts (`02/18`) must not be applied.
- **Why.** On HTW regulations, the hardest failures are not missing text but applying the wrong version to a student's enrolment cohort (e.g. `dev-c-14`: 2024 digital-only thesis rule applied to an Oct 2024 student under the 2019 printed-copy rule). On the practice set, `V2` was the only grounded variant with 0 wrong answers.
- **Not done.** Adding a seventh `V2 + V1D` hybrid variant mid-project: it would increase blind human grading load on the frozen 50; instead we document it as a recommended next step.
- **Lecture.** L05 slide 29 (p. 192), two of the four grounded failure causes: `outdated passage` and `passage ignored`.

### 1.6 Prompt versioning (`p1 → p2`) tuned on dev only
- **What.** Prompts are versioned in `src/answer/prompts.py` and logged in every `config.yaml`. Only three concrete dev-set failures were fixed from `p1` to `p2` (German-only quote in `V1D`, 100% refusal confidence in `V1T`, invented older-cohort rule in `V2`); `V1` stayed byte-identical.
- **Why.** Tuning on the 21 practice questions keeps the 50 frozen test questions (`eval/questions.jsonl`) completely uncontaminated.
- **Not done.** Editing prompts after looking at any frozen-50 output.
- **Lecture.** L05 slide 20 (p. 183), held-out eval never seen while tuning. L05 slide 24 (p. 187), step 3 ("Split: 40 for development, 10 held out that nobody looks at until the end").

## 2 · Calibration and UX for uncertainty

### 2.1 Strip stated confidence before showing answers to students
- **What.** `split_confidence()` in `src/answer/parse.py` parses `Confidence: NN%` for offline analysis and removes it from `answer_for_student`.
- **Why.** On `V1T p2`, `gemini-3.1-flash-lite` stated 100% confidence on every answered question including a wrong one (Brier 0.0625 vs. 0.0586 constant baseline), and small `qwen2.5:3b` omitted confidence on 6/9 answers. Showing raw percentages misleads students into trusting wrong legal rules.
- **Not done.** Displaying a confidence bar or percentage badge in the student UI.
- **Lecture.** L05 slide 28 (p. 191), RLHF models are systematically overconfident. L06 slide 15 (p. 214), UX for uncertainty ("Showing a confidence number does not make trust match accuracy"; Bansal et al., CHI 2021).

### 2.2 Proper scoring rules for calibration (`scripts/calibrate.py`)
- **What.** `src/answer/calibration.py` computes Brier score, constant-accuracy reference Brier, ECE, reliability bins, refusal-target violations (`>= t`), and `answered_but_labelled_refused` on answered items only (`partial = 0` by default, with an option to check `partial = 0.5`).
- **Why.** Comparing Brier score against the constant-accuracy baseline shows immediately whether stated confidence carries more information than always predicting the model's average accuracy.
- **Not done.** Including refusals in the Brier score (which would hide overconfidence on actual answers behind 0% refusals).
- **Lecture.** L05 slide 28 (p. 191), reliability diagrams and Brier score. L05 slide 30 (p. 193), proper scoring rules.

### 2.3 Readable legal citations for students (`render_for_student`)
- **What.** Internal chunk IDs like `[23_25_p020_01]` are replaced with readable document titles, section names and PDF page numbers (`[RStPO Ba/Ma 2024/2025, § 18, PDF p. 20]`).
- **Why.** Students cannot verify an opaque internal chunk ID, and unverifiable citations invite automation bias.
- **Not done.** Linking to printed bulletin page numbers without the PDF page: official bulletins start at offset pages (e.g. p. 227), which confuses students opening the PDF.
- **Lecture.** L05 slide 29 (p. 192), verifiable citations. L06 slide 15 (p. 214), helping users check the source rather than blindly accepting AI output.

## 3 · Experimental isolation (gold vs. retrieval vs. long context)

### 3.1 Gold mode vs. retrieval mode on identical section chunks
- **What.** `scripts/run_answers.py` runs the same prompts in **gold mode** (exact gold pages from `eval/questions.jsonl`) and **retrieval mode** (Role B's top-5 `b_dense_bgem3_section_8doc` chunks), both reading Role A's `data/processed/chunks_section.jsonl`.
- **Why.** Gold mode gives the upper bound (answer-step errors only); subtracting retrieval mode from gold mode isolates search misses from prompt/generation errors. Using the exact same chunk file in both modes removes chunking as a confounder.
- **Not done.** Running gold mode on whole-page chunks while running retrieval mode on section chunks on the frozen 50.
- **Lecture.** L05 slide 29 (p. 192), separating the four grounded failure causes (`retrieval miss` vs. `passage ignored`, `outdated passage`, `citation does not support claim`).

### 3.2 Multi-page chunk lookup (`chunk_pages`)
- **What.** `chunk_pages()` in `scripts/run_answers.py` and `scripts/check_gold_chunks.py` checks every page listed in Role A's `pages` array (`c.get("pages") or [c["page"]]`) instead of only the starting `page`.
- **Why.** Most of Role A's chunks span multiple pages (486/737 section chunks, 231/262 fixed chunks). Checking only `page` silently dropped spanned pages (fixed coverage jumped 220 → 270 pages; section 255 → 269 pages).
- **Not done.** Splitting Role A's sections back into single pages, which would cut legal paragraphs in half.
- **Lecture.** L05 slide 21 (p. 184): scores depend on the harness, "the script that runs a benchmark"; a gold-mode lookup that drops gold pages would have made the answer step look worse than it is.

### 3.3 Controlled long-context ablation (`LC V1` vs. `LC V2` vs. `RAG V2`)
- **What.** After Angela ran Long-Context with prompt `V1` (all 270 pages in one prompt), Role C ran an ablation with prompt `V2` on the same 21 practice questions (`runs/c_dev21p2_longcontext_flashlite31_V2`).
- **Why.** Answers the obvious objection: "Did RAG only beat Long-Context because RAG had the better `V2` prompt?" Even with `V2`, Long-Context cost ~85× more, still had 4 citation failures, and still copied from the repealed 2017 PDF (`dev-c-21`) despite a "repealed" header on that page.
- **Not done.** Modifying Role E's `LC V1` run or logs; kept strictly as a separate Role C ablation.
- **Lecture.** L04 slide 42 (p. 147), longer context scales prefill and KV-cache cost. L05 slide 29 (p. 192), outdated-passage and citation failures persist even when every document is in the prompt.

### 3.4 Retriever selection checked on non-frozen questions (`dense_rerank`)
- **What.** The Priority-1 runs used dense + section chunks, picked from the frozen-50 Recall@5 table. Afterwards I re-ran the comparison on the 15 practice + 21 dev questions only (29 answerable), adding one hypothesis-driven method: rerank the dense top 15 with the same cross-encoder, without BM25 (`--method dense_rerank` in Role B's `scripts/run_search.py`).
- **Why.** Choosing a retriever on the test set is a mild form of test-set leakage. On dev/practice the winner is dense_rerank on section chunks (79.3 %; plain dense on section chunks only 62.1 %, 4th). Run once on the frozen 50 it reaches 77.5 % Recall@5 (dense 67.5 %), so V2 was also run on it as an extra final-50 run.
- **Not done.** Tuning `rerank_k` or weights further; replacing the Priority-1 runs. Both retrievals are reported, the first with this caveat.
- **Lecture.** L05 slide 20 (p. 183), held-out set never seen while tuning. L05 slide 24 (p. 187), step 3.

## 4 · Model selection, cost accounting and reliability

### 4.1 Shared model: `gemini-3.1-flash-lite` over `qwen2.5:3b` and `gemini-3.8-flash`
- **What.** Tested three models on the 21 practice questions before locking the shared model: local `qwen2.5:3b` (collapsed: 7/17 wrong refusals, missing confidence on 6/9 answers), `gemini-3.8-flash` (1/21 answers in 9 hours overnight under free-tier 429/503 limits, 55 s/answer), and `gemini-3.1-flash-lite` (finished all practice runs reliably, ~€0.0005/answer paid-tier equivalent).
- **Why.** One shared model across all variants and baselines keeps comparisons apples-to-apples and meets Role E's cost targets.
- **Not done.** Mixing different models across variants or running an unrepeatable flagship model that blows the free-tier quota.
- **Lecture.** L04 slide 43 (p. 148), API vs. self-hosting arithmetic. L05 slide 11 (p. 174), latency and token cost of reasoning models. L05 slide 24 (p. 187), step 4 ("Track three numbers together: pass rate, cost per run, and latency").

### 4.2 Counting hidden reasoning tokens as billed output (`tokens_out`, `tokens_reasoning`)
- **What.** Probing `gemini-3.8-flash` showed 288 billed output tokens for a 49-token visible reply: 239 hidden reasoning tokens, about 6× the visible answer (one answer, so an illustration, not a measurement). Updated `src/answer/llm.py` and `pipeline.py` so `tokens_out` includes reasoning tokens (with `tokens_reasoning` recorded separately).
- **Why.** Pricing only visible output tokens would have understated the output cost of that answer about 6× in Role E's business case (the lecture reports up to 15–20× more tokens for reasoning models).
- **Not done.** Ignoring reasoning tokens or relying on character-count estimates for final costs.
- **Lecture.** L05 slide 11 (p. 174), "Thinking is billed as output" (reasoning models using up to 15–20× more output tokens). L05 slide 12 (p. 175), when thinking helps and when it only adds latency/cost.

### 4.3 Temperature 0, prompt-hash caching, retries and priority-ordered runs
- **What.** Every run uses `temperature = 0.0`, caches responses by `(model, prompt_hash)` in `.cache/llm/`, retries timeouts and transient HTTP errors, and executes core runs first (Priority 1: `CB`, `V1/V1T/V2` gold & retrieval) before optional ablations (`V0`, `V1D`, fixed-chunk `V2`).
- **Why.** Maximises reproducibility, avoids paying or burning quota twice when free-tier 503/429 outages interrupt a batch, and guarantees Role D and Role E are never blocked waiting for secondary runs.
- **Not done.** Running all 12 runs in arbitrary order without caching (which would lose partial progress on every 503).
- **Lecture.** L05 slide 24 (p. 187), repeatable, tracked eval runs.

### 4.4 Freezing `parse.py` mid-experiment (`q27` shortened-citation limitation)
- **What.** In frozen-50 `V1` gold, `q27` abbreviated `[15_25_p010_01]` to `[10_01]`, bypassing `_ID_LIKE` regex (`^[\w.\-/]+_p\d{3}(_\d{2})?$`) so both `cited_chunk_ids` and `invalid_citations` came back empty.
- **Why.** We intentionally left `parse.py` unchanged mid-run so all 12 final runs execute identical code. The grading sheet shows "(no citation)" when `cited_chunk_ids` is empty (`scripts/labels.py`), so the human grader sees the missing citation, and documenting it honestly shows why automated regex checks still need human review.
- **Not done.** Quietly patching the parser after half the final runs finished.
- **Lecture.** L05 slide 24 (p. 187), step 4: run the whole set on every change of prompt, model, retrieval or tool, so a parser change mid-run would mix two systems in one table. L06 slide 25 (p. 224), a person reads every diff and runs the tests that matter.

## 5 · Team contracts and quality checks

### 5.1 Page-based hand-off contracts (`[doc, page]`) instead of chunk IDs
- **What.** Defined `docs/HANDOVERS.md` so gold references use `[doc, page]` rather than chunk IDs, and every run writes standard `answers.jsonl` + `config.yaml` with repo-relative paths.
- **Why.** Role A could re-chunk all 8 PDFs and Role B could switch retrieval methods without invalidating Role D's frozen 50 or Role C's gold-mode scripts.
- **Not done.** Hard-coding chunk IDs or absolute home-directory paths in configs.
- **Lecture.** L04 slides 50–51 (pp. 155–156), modular RAG architecture with clean boundaries between indexing, retrieval and generation.

### 5.2 Shared cost/latency summary script (`scripts/summarize_runs.py`)
- **What.** Built `scripts/summarize_runs.py` to aggregate average input/output/reasoning tokens, paid-tier € per answer, and median latency into `business/run_costs_role_c_practice.csv` and `business/run_costs_role_c_final50.csv` matching Role D and Role E's column names.
- **Why.** Gives Role E exact measured numbers rather than manual spreadsheets, and flags clearly when free-tier retry waits inflate median latency.
- **Lecture.** L04 slides 42–43 (pp. 147–148), token-level inference economics. L05 slide 24 (p. 187), tracking pass rate, cost and latency together.

### 5.3 Unit tests, human review and transparent AI-use logging
- **What.** 47 Role C unit tests (68/68 repo-wide), manual verification of all 330 dev/LC answers, MD5 verification of PDF URLs in `SOURCES.md`, and dated entries in `AI_USE_LOG.md` logging both AI-generated code and AI errors caught.
- **Why.** Ensures every merged diff is tested, reproducible, and explainable line by line in the individual Q&A.
- **Lecture.** L06 slide 25 (p. 224), rules for the case study: read every diff, run the tests that matter, log AI tools and models transparently.
