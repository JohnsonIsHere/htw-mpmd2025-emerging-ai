# Work log: [Your Name] (Role [A–E] · [part])

Copy this file to `logs/<your-name>.md` (lower case, hyphens: `logs/chang-hsuan-yang.md`).
One entry per working day, 5 minutes at the end of the day. Write it in your own words: it is your report material, and the lecturer may ask about anything in it.

---

## YYYY-MM-DD

**What I did**
- [the concrete thing, with the file or run: `runs/b_bm25_top5/`]

**What I tried and what came out**
- [variant A vs variant B, with the numbers from a saved run]

**What failed / what I changed**
- [the bug, the wrong idea, the fix. Failures are the most valuable part for the report.]

**Why I chose this** (link to the lecture where you can)
- [one or two sentences]

**AI use today** (also add a row to `AI_USE_LOG.md`)
- [tool, what it produced, what I changed; anything it got wrong]

**Blocked by / next**
- [what I'm waiting for, from whom; what I do next]




Latest runs

Wrote 50 queries -> runs\b_8pdf_bm25_section/retrieval.jsonl
=== runs/b_8pdf_bm25_section/retrieval.jsonl ===
  Recall@5 [all]: 19/40 (47.5%)
  Recall@5 [en]: 8/28 (28.6%)
  Recall@5 [de]: 11/12 (91.7%)
  Misses (21): ['q03', 'q05', 'q07', 'q08', 'q11', 'q12', 'q13', 'q14', 'q15', 'q16']
  Wrote 50 queries -> runs\b_8pdf_dense_section/retrieval.jsonl
=== runs/b_8pdf_dense_section/retrieval.jsonl ===
  Recall@5 [all]: 27/40 (67.5%)
  Recall@5 [en]: 15/28 (53.6%)
  Recall@5 [de]: 12/12 (100.0%)
  Misses (13): ['q07', 'q12', 'q13', 'q15', 'q16', 'q17', 'q31', 'q32', 'q34', 'q37']
Wrote 50 queries -> runs\b_8pdf_hybrid_rrf_section/retrieval.jsonl
=== runs/b_8pdf_hybrid_rrf_section/retrieval.jsonl ===
  Recall@5 [all]: 22/40 (55.0%)
  Recall@5 [en]: 10/28 (35.7%)
  Recall@5 [de]: 12/12 (100.0%)
  Misses (18): ['q07', 'q08', 'q11', 'q12', 'q13', 'q14', 'q15', 'q16', 'q17', 'q18']
Wrote 50 queries -> runs\b_8pdf_bm25_fixed/retrieval.jsonl
=== runs/b_8pdf_bm25_fixed/retrieval.jsonl ===
  Recall@5 [all]: 13/40 (32.5%)
  Recall@5 [en]: 6/28 (21.4%)
  Recall@5 [de]: 7/12 (58.3%)
  Misses (27): ['q03', 'q05', 'q06', 'q07', 'q08', 'q11', 'q12', 'q13', 'q14', 'q15']
Wrote 50 queries -> runs\b_8pdf_dense_fixed/retrieval.jsonl
=== runs/b_8pdf_dense_fixed/retrieval.jsonl ===
  Recall@5 [all]: 22/40 (55.0%)
  Recall@5 [en]: 13/28 (46.4%)
  Recall@5 [de]: 9/12 (75.0%)
  Misses (18): ['q07', 'q08', 'q11', 'q12', 'q13', 'q15', 'q16', 'q17', 'q26', 'q27']
Wrote 50 queries -> runs\b_8pdf_hybrid_rrf_fixed/retrieval.jsonl
=== runs/b_8pdf_hybrid_rrf_fixed/retrieval.jsonl ===
  Recall@5 [all]: 21/40 (52.5%)
  Recall@5 [en]: 9/28 (32.1%)
  Recall@5 [de]: 12/12 (100.0%)
  Misses (19): ['q07', 'q08', 'q11', 'q12', 'q13', 'q14', 'q15', 'q16', 'q17', 'q18']

  === runs/b_8pdf_hybrid_rerank_section/retrieval.jsonl ===
  Recall@5 [all]: 23/40 (57.5%)
  Recall@5 [en]: 11/28 (39.3%)
  Recall@5 [de]: 12/12 (100.0%)
  Misses (17): ['q07', 'q08', 'q11', 'q12', 'q13', 'q14', 'q15', 'q16', 'q17', 'q18']
=== runs/b_8pdf_hybrid_rerank_fixed/retrieval.jsonl ===
  Recall@5 [all]: 23/40 (57.5%)
  Recall@5 [en]: 11/28 (39.3%)
  Recall@5 [de]: 12/12 (100.0%)
  Misses (17): ['q07', 'q08', 'q11', 'q12', 'q13', 'q14', 'q15', 'q16', 'q17', 'q18']


## 2026-11-30 — Phase 1 Practice Runs (`page_chunks.jsonl`, all 8 PDFs, `eval/practice.jsonl`)

  "Experiment (eval/questions.jsonl, 8 PDFs)",Chunking,Method,Recall@5 [all] (n=40),Recall@5 [en] (n=28),Recall@5 [de] (n=12)

| Run (`runs/<exp>/`) | Method | Recall@5 All (n=12) | Recall@5 EN (n=8) | Recall@5 DE (n=4) |
|---|---|---:|---:|---:|
| `b_8pdf_bm25_section` | BM25 | 47.5% (19/40) | 28.6% (8/28) | 91.7% (11/12) |
| `b_8pdf_dense_section` | Dense (`bge-m3`) | 67.5% (27/40) | 53.6% (15/28) | 100.0% (12/12) |
| `b_8pdf_hybrid_rrf_section` | Hybrid RRF (50/50) | 55.0% (22/40) | 35.7% (10/28) | 100.0% (12/12) | 
| `b_8pdf_hybrid_rerank_section` | Hybrid RRF + `bge-reranker-v2-m3` | 57.5% (23/40) | 39.3% (11/28) | 100.0% (12/12) | 
| `b_8pdf_bm25_fixed` | BM25 | 32.5% (13/40) | 21.4% (6/28) | 58.3% (7/12) |
| `b_8pdf_dense_fixed` | Dense (`bge-m3`) | 55.0% (22/40) | 46.4% (13/28) | 75.0% (9/12) | 
| `b_8pdf_hybrid_rrf_fixed` | Hybrid RRF (50/50) | 52.5% (21/40) | 32.1% (9/28) | 100.0% (12/12) | 
| `b_8pdf_hybrid_rerank_fixed` | Hybrid RRF + `bge-reranker-v2-m3` | 57.5% (23/40) | 39.3% (11/28)| 100.0% (12/12)

  "Experiment (eval/questions.jsonl, 8 PDFs)",Chunking,Method,Recall@5 [all] (n=40),Recall@5 [en] (n=28),Recall@5 [de] (n=12)

Key Takeaways for Your Report & Log:Winner: b_8pdf_dense_section (67.5% overall, 100.0% DE, 53.6% EN), beating Hybrid RRF + Rerank by +10.0% overall.Why Dense beat Hybrid/Rerank on the 8-PDF set: BM25 struggles on cross-lingual EN→DE regulation queries (28.6% EN on section, 21.4% EN on fixed). Weighting BM25 at 50/50 degraded the RRF candidate pool for English queries (53.6% → 35.7%), and reranking the top-15 RRF candidates only recovered +1 EN hit (39.3%).Chunking: section chunks beat or tied fixed chunks on every method (+15.0% on BM25, +12.5% on Dense, +2.5% on Hybrid RRF, tied at 57.5% on Hybrid Rerank).   



Role B (Phase 2) is complete on all 8 PDFs (origin/role-b-search).

All 8 runs (bm25, dense, hybrid_rrf, hybrid_rerank × section & fixed) are pushed under runs/b_8pdf_*/ with retrieval.jsonl and config.yaml.

Best run for Role C / Role D: runs/b_8pdf_dense_section/retrieval.jsonl (67.5% Recall@5 overall — 100.0% DE, 53.6% EN).

Full breakdown and findings are logged in logs/lakshya.md. Ready to open a PR into main whenever you're ready.





# Work log: Lakshya Garg (Role B · Search & Retrieval)

One entry per working day. What I built, what I tried, what failed, and what I changed, with pointers to files and runs.

---

## 2026-11-30

### My role: B · Search (chunks → ranked chunks)

**What I built**
- `scripts/build_embeddings.py`: embeds chunk JSONL files locally via Ollama (`bge-m3`, 1024-dim, L2-normalized) and saves `data/processed/embeddings_<tag>.npy` + `.ids.json` (no vector database needed at ~737 chunks; exact dot-product search runs in milliseconds).
- `scripts/run_search.py`: unified retrieval runner supporting four methods — `bm25` (`rank_bm25` with German/English `snowballstemmer`), `dense` (`bge-m3`), `hybrid_rrf` (Reciprocal Rank Fusion, $k=60$), and `hybrid_rrf_rerank` (`BAAI/bge-reranker-v2-m3` cross-encoder). Writes `runs/<exp>/retrieval.jsonl` and `config.yaml` matching `docs/HANDOVERS.md`.
- `scripts/eval_retrieval.py`: LLM-free retrieval evaluator computing Recall@5 overall, EN, and DE against `gold_pages`.

**What I tried and what came out (Phase 1 — Practice tuning on `eval/practice.jsonl`)**
- Tested BM25, dense, hybrid RRF, and hybrid RRF + cross-encoder reranking on the practice set.
- Best practice configuration: 50/50 Hybrid RRF (`--w-bm25 0.5 --w-dense 0.5`) + top-15 reranking (`--rerank-k 15`), reaching **50.0% Recall@5 overall (100.0% DE, 25.0% EN)**.
- Locked these hyperparameters before touching the frozen 50-question set (`eval/questions.jsonl`).

**What failed / what I changed**
- **Missing PDFs in early chunks:** Initial 50-question runs scored only 22–32% Recall@5 because the early `chunks_fixed.jsonl` / `chunks_section.jsonl` files only contained 4 of the 8 regulation PDFs (missing `23_25`, `17_19`, `14_25`, `02_18`). Flagged to the team and waited for the full 8-PDF chunk files before running Phase 2.
- **CPU reranker speed:** `BAAI/bge-reranker-v2-m3` was very slow on CPU at full context length. Set `max_length=512` and `--rerank-k 15` to keep reranking tractable without truncating key regulation text.
- **Multi-page chunks:** Updated `eval_retrieval.py` to check `chunk.get("pages") or [chunk["page"]]` so chunks spanning multiple PDF pages are scored accurately.

**Why I chose this**
- Multilingual embeddings (`bge-m3`) are essential because 28 of 40 answerable test questions are in English while the binding regulations are primarily in German.
- Combining BM25 with dense vectors via RRF tests whether exact legal identifiers (`§ 18`, `5,0`, German compounds) complement semantic search.

**AI use today** (logged in `AI_USE_LOG.md`)
- Used Gemini to scaffold `build_embeddings.py`, `run_search.py`, and `eval_retrieval.py`, and to debug PowerShell / `uv` commands. Verified all file schemas against `docs/HANDOVERS.md` and caught/fixed `desktop.ini` git sync issues and `max_length` CPU bottlenecks.

**Blocked by / next**
- Waiting for Role A's complete 8-PDF `chunks_fixed.jsonl` and `chunks_section.jsonl` to be merged into `main`, then re-embed and run the full 8-experiment matrix on `eval/questions.jsonl`.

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

**Key findings & failure analysis**
1. **Winner: `b_8pdf_dense_section` (67.5% overall, 100.0% DE, 53.6% EN)** — outperforms Hybrid RRF + Rerank by +10.0 percentage points overall.
2. **Why Dense beat 50/50 Hybrid & Rerank:** BM25 struggles severely on cross-lingual EN→DE regulation queries (28.6% EN on section, 21.4% EN on fixed). Giving BM25 equal 50/50 weight in RRF diluted the top-15 candidate pool for English queries (53.6% → 35.7%), and the cross-encoder could only recover +1 EN hit (39.3%) from that weakened candidate pool.
3. **Section chunking beat fixed chunking** across every retrieval method (+15.0% BM25, +12.5% Dense, +2.5% Hybrid RRF, tied at 57.5% on Hybrid Rerank), because paragraph-aligned chunks keep legal rules intact.
4. **English Recall@5 is a strict lower bound:** Several EN "misses" (e.g., `q12`, `q17`) retrieve the official English translation page of the exact right paragraph while `gold_pages` lists only the binding German page.

**What failed / what I changed**
- `git merge origin/main` initially aborted because 5 untracked local files (`chunks_*.jsonl`, `questions.jsonl`, etc.) conflicted with newly tracked files on `main`. Backed them up, merged cleanly, and removed the temporary backup.
- Local Google Drive sync repeatedly generated `desktop.ini` files inside `.git/` and `runs/`. Added targeted `git add` commands and `.git/` cleanup to keep commits clean.
- Re-ran `b_8pdf_bm25_section` and built 8-PDF embeddings before running `dense`/`hybrid_rrf` after hitting a `FileNotFoundError` for the new `.npy` files.

**AI use today** (logged in `AI_USE_LOG.md`)
- Used Gemini to write the Google Colab T4 GPU reranking notebook script, PowerShell zip/verification commands, and to structure this log.
- *AI error caught:* The first Colab script assumed `retrieval.jsonl` contained 15 candidates (default `--top-k` is 10); fixed by explicitly generating top-15 RRF candidate lists (`--top-k 15`) before zipping for Colab.

**Next**
- Update `AI_USE_LOG.md` and `SOURCES.md`, open final PR (`role-b-search` → `main`), and hand off `runs/b_8pdf_dense_section/retrieval.jsonl` to Role C (Chang) and Role D (Tales) for final end-to-end RAG evaluation.