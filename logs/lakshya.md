# Work log: Lakshya Garg (Role B · Search & Retrieval)

One entry per working day. What I built, what I tried, what failed, and what I changed, with pointers to files and runs.

---

## 2026-11-30

### My role: B · Search (chunks → ranked chunks)

**What I built**
- `scripts/build_embeddings.py`: embeds chunk JSONL files locally via Ollama (`bge-m3`, 1024-dim, L2-normalized) and writes `data/processed/embeddings_<tag>.npy` + `.ids.json` (no vector database needed at ~737 chunks; exact dot-product search runs in milliseconds).
- `scripts/run_search.py`: unified retrieval runner supporting four methods — `bm25` (`rank_bm25` with German/English `snowballstemmer`), `dense` (`bge-m3`), `hybrid_rrf` (Reciprocal Rank Fusion, k = 60), and `hybrid_rrf_rerank` (`BAAI/bge-reranker-v2-m3` cross-encoder). Writes `runs/<exp>/retrieval.jsonl` and `config.yaml` matching `docs/HANDOVERS.md`.
- `scripts/eval_retrieval.py`: LLM-free retrieval evaluator computing Recall@5 overall, EN, and DE against `gold_pages`.

**What I tried and what came out (Phase 1 — Practice tuning on `eval/practice.jsonl`)**
- Tested BM25, dense, hybrid RRF, and hybrid RRF + cross-encoder reranking on the 30 Nov practice set (12 answerable questions, before English gold pages were added) before touching the frozen 50-question set.
- Saved winning Phase 1 run (`runs/b_hybrid_rerank_bgem3_page_practice`, `--w-bm25 0.3 --w-dense 0.7`, `--rerank-k 15`) reached **41.7% Recall@5 (5/12: 75.0% DE, 25.0% EN)**. Because 50/50 RRF beat 30/70 RRF without reranking (**33.3% vs. 25.0%**), I locked 50/50 RRF (`--w-bm25 0.5 --w-dense 0.5`) + top-15 reranking for Phase 2 before running on `eval/questions.jsonl`.

**What failed / what I changed**
- **Missing PDFs in early chunks:** Initial 50-question runs scored only 22–32% Recall@5 because early `chunks_fixed.jsonl` and `chunks_section.jsonl` files only contained 4 of the 8 regulation PDFs (missing `23_25`, `17_19`, `14_25`, `02_18`). Flagged to the team and waited for the complete 8-PDF chunk files.
- **CPU reranker speed:** `BAAI/bge-reranker-v2-m3` was very slow on CPU at full context length. Set `max_length=512` and `--rerank-k 15` to keep reranking tractable without truncating key regulation text.
- **Multi-page chunks:** Updated `eval_retrieval.py` to check `chunk.get("pages") or [chunk["page"]]` so chunks spanning multiple PDF pages are scored accurately.

**Why I chose this** (links to the lecture)
- Multilingual embeddings (`bge-m3`) are necessary because 28 of 40 answerable test questions are in English while the binding regulations are primarily in German.
- Combining BM25 with dense vectors via RRF tests whether exact legal identifiers (§ numbers, grade cutoffs, German compounds) complement semantic search.

**AI use today** (logged in `AI_USE_LOG.md`)
- Used Gemini to scaffold `build_embeddings.py`, `run_search.py`, and `eval_retrieval.py`, and to debug PowerShell / `uv` commands. Verified output schemas against `docs/HANDOVERS.md` and added `max_length=512` and multi-page evaluation fixes myself.

**Blocked by / next**
- Waiting for Role A's complete 8-PDF `chunks_fixed.jsonl` and `chunks_section.jsonl` in `main`, then re-embed and run the full 8-experiment matrix on `eval/questions.jsonl`.

---

## 2026-12-02

**What I did (Phase 2 — Full 8-PDF Matrix on Frozen `eval/questions.jsonl`)**
- Merged `origin/main` into `role-b-search` and verified all 8 PDFs (`02_18_Zulassungsordnung`, `14_25`, `15_25`, `17_19`, `19_22`, `23_25`, `RStPO_23_25_EN`, `module_handbook_mpmd_2024`) were present in both `chunks_section.jsonl` (737 chunks) and `chunks_fixed.jsonl` (262 chunks).
- Built 8-PDF embeddings: `data/processed/embeddings_bgem3_section_8pdf.npy` `(737, 1024)` and `data/processed/embeddings_bgem3_fixed_8pdf.npy` `(262, 1024)`.
- Executed all 8 Phase 2 experiments (`bm25`, `dense`, `hybrid_rrf`, `hybrid_rrf_rerank` × `section` & `fixed`) on all 50 frozen questions (`runs/b_8pdf_*/`). Offloaded the two `BAAI/bge-reranker-v2-m3` cross-encoder rerank runs (`rerank_k=15`, `max_length=512`) to a Google Colab T4 GPU (~45s vs ~60 min on local CPU), then evaluated locally with `scripts/eval_retrieval.py`.

**What I tried and what came out (Recall@5 on 40 answerable frozen questions: 28 EN, 12 DE)**

| Experiment (`runs/<exp>/`) | Chunking | Method | Recall@5 All (n=40) | Recall@5 EN (n=28) | Recall@5 DE (n=12) |
|---|---|---|---:|---:|---:|
| `b_8pdf_bm25_section` | section | BM25 | 47.5% (19/40) | 28.6% (8/28) | 91.7% (11/12) |
| **`b_8pdf_dense_section`** | **section** | **Dense (`bge-m3`)** | **67.5% (27/40)** | **53.6% (15/28)** | **100.0% (12/12)** |
| `b_8pdf_hybrid_rrf_section` | section | Hybrid RRF (50/50) | 55.0% (22/40) | 35.7% (10/28) | 100.0% (12/12) |
| `b_8pdf_hybrid_rerank_section` | section | Hybrid RRF + `bge-reranker-v2-m3` | 57.5% (23/40) | 39.3% (11/28) | 100.0% (12/12) |
| `b_8pdf_bm25_fixed` | fixed | BM25 | 32.5% (13/40) | 21.4% (6/28) | 58.3% (7/12) |
| `b_8pdf_dense_fixed` | fixed | Dense (`bge-m3`) | 55.0% (22/40) | 46.4% (13/28) | 75.0% (9/12) |
| `b_8pdf_hybrid_rrf_fixed` | fixed | Hybrid RRF (50/50) | 52.5% (21/40) | 32.1% (9/28) | 100.0% (12/12) |
| `b_8pdf_hybrid_rerank_fixed` | fixed | Hybrid RRF + `bge-reranker-v2-m3` | 57.5% (23/40) | 39.3% (11/28) | 100.0% (12/12) |

*Note:* Results match Chang's independent 8-doc rerun (`runs/b_*_bgem3_*_8doc`) verbatim.

**Key findings & failure analysis**
1. **Winner: `b_8pdf_dense_section` (67.5% overall, 100.0% DE, 53.6% EN)** — beats Hybrid RRF + Rerank by +10.0 percentage points overall.
2. **Why Dense beat 50/50 Hybrid & Rerank:** BM25 struggles on cross-lingual EN→DE regulation queries (28.6% EN on section, 21.4% EN on fixed). Equal 50/50 RRF weighting diluted the top-15 candidate pool for English queries (53.6% → 35.7%), and cross-encoder reranking only recovered +1 EN hit (39.3%).
3. **Section chunking beat fixed chunking** across every retrieval method (+15.0% BM25, +12.5% Dense, +2.5% Hybrid RRF, tied at 57.5% on Hybrid Rerank), because paragraph-aligned chunks keep legal rules intact.
4. **English Recall@5 is a strict lower bound:** Several EN misses (e.g., `q12`, `q17`) retrieve the official English translation page of the exact right paragraph while `gold_pages` lists only the binding German page.

**What failed / what I changed**
- `git merge origin/main` initially aborted due to 5 untracked local files conflicting with newly tracked files on `main`; backed them up, merged cleanly, and deleted the backup.
- Local Google Drive sync repeatedly generated `desktop.ini` files inside `.git/` and `runs/`; used targeted `git add` commands and `.git/` cleanup to keep commits clean.
- Re-ran `b_8pdf_bm25_section` and built 8-PDF embeddings before `dense`/`hybrid_rrf` after hitting a `FileNotFoundError` for the new `.npy` files.

**AI use today** (logged in `AI_USE_LOG.md`)
- Used Gemini for the Google Colab T4 GPU reranking script and PowerShell verification commands.
- *AI error caught:* Initial Colab script reranked top-10 instead of top-15 because `run_search.py` defaults to `--top-k 10`; fixed by exporting `--top-k 15` RRF candidate lists before reranking.

---

## 2026-12-03

**What I did (Phase 3 — Documentation & PR Handover)**
- Cleaned up `logs/lakshya.md` to match team format, added Role B entries to `AI_USE_LOG.md`, and added graded technical references (`bge-m3`, `BAAI/bge-reranker-v2-m3`, RRF, BM25) to `SOURCES.md`.
- Opened final Pull Request (`role-b-search` → `main`) and handed off `runs/b_8pdf_dense_section/retrieval.jsonl` to Role C (Chang) and Role D (Tales).

**Next**
- Support Role C & Role D with final retrieval-mode error analysis and populate Role B's section in the final report and presentation slides.

---

## 2026-12-04 — Blind Human Grading (Final 50)

**What I did**
- Synced `main` after PR #21 merge and verified all Role B artifacts (`runs/b_8pdf_*`, `AI_USE_LOG.md`, `SOURCES.md`).
- Completed blind human grading of assigned 90-row batch (`eval/final50_grading/lakshya/label_sheet_filled_lakshya.csv`) using `eval/LABELLING_GUIDE.md` (answer accuracy, refusal checks, and cited-page claim verification) to support Role D's gold-standard evaluation and AI-judge benchmark.

---

## 2026-12-05 — Retrieval Failure Analysis & Final Review

**What I did**
- Ran head-to-head miss analysis comparing `runs/b_8pdf_dense_section` (27/40, 67.5% Recall@5; 13 EN misses) against Role C's follow-up run `runs/b_dense_rerank_bgem3_section_8doc` (31/40, 77.5% Recall@5; 9 EN misses, 100.0% DE).
- Confirmed reranking plain dense top-15 fixed 5 misses (`q12`, `q13`, `q15`, `q34`, `q42`) with only 1 regression (`q08`), and that most remaining EN misses retrieve official English translation pages (`35/40`, 87.5% when counted).
- Verified Role B numbers, chart values, and stack details on Slides 7–8 and prepared Role B handover notes for the final report and presentation.
