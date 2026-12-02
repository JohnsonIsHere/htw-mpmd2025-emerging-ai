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


Wrote 50 queries -> runs\b_bm25_bgem3_section/retrieval.jsonl
=== runs/b_bm25_bgem3_section/retrieval.jsonl ===
  Recall@5 [all]: 9/40 (22.5%)
  Recall@5 [en]: 3/28 (10.7%)
  Recall@5 [de]: 6/12 (50.0%)
  Misses (31): ['q02', 'q03', 'q05', 'q06', 'q07', 'q08', 'q11', 'q12']
Wrote 50 queries -> runs\b_dense_bgem3_section/retrieval.jsonl
=== runs/b_dense_bgem3_section/retrieval.jsonl ===
  Recall@5 [all]: 12/40 (30.0%)
  Recall@5 [en]: 7/28 (25.0%)
  Recall@5 [de]: 5/12 (41.7%)
  Misses (28): ['q03', 'q06', 'q07', 'q08', 'q11', 'q12', 'q13', 'q14']
Wrote 50 queries -> runs\b_hybrid_rrf_bgem3_section/retrieval.jsonl
=== runs/b_hybrid_rrf_bgem3_section/retrieval.jsonl ===
  Recall@5 [all]: 11/40 (27.5%)
  Recall@5 [en]: 5/28 (17.9%)
  Recall@5 [de]: 6/12 (50.0%)
  Misses (29): ['q03', 'q06', 'q07', 'q08', 'q11', 'q12', 'q13', 'q14']
Wrote 50 queries -> runs\b_bm25_bgem3_fixed/retrieval.jsonl
=== runs/b_bm25_bgem3_fixed/retrieval.jsonl ===
  Recall@5 [all]: 8/40 (20.0%)
  Recall@5 [en]: 3/28 (10.7%)
  Recall@5 [de]: 5/12 (41.7%)
  Misses (32): ['q01', 'q03', 'q05', 'q06', 'q07', 'q08', 'q11', 'q12']
Wrote 50 queries -> runs\b_dense_bgem3_fixed/retrieval.jsonl
=== runs/b_dense_bgem3_fixed/retrieval.jsonl ===
  Recall@5 [all]: 11/40 (27.5%)
  Recall@5 [en]: 6/28 (21.4%)
  Recall@5 [de]: 5/12 (41.7%)
  Misses (29): ['q03', 'q06', 'q07', 'q08', 'q11', 'q12', 'q13', 'q14']
Wrote 50 queries -> runs\b_hybrid_rrf_bgem3_fixed/retrieval.jsonl
=== runs/b_hybrid_rrf_bgem3_fixed/retrieval.jsonl ===
  Recall@5 [all]: 10/40 (25.0%)
  Recall@5 [en]: 4/28 (14.3%)
  Recall@5 [de]: 6/12 (50.0%)
  Misses (30): ['q03', 'q05', 'q06', 'q07', 'q08', 'q11', 'q12', 'q13']

  ## 2026-11-30 — Phase 1 Practice Runs (`page_chunks.jsonl`, all 8 PDFs, `eval/practice.jsonl`)

| Run (`runs/<exp>/`) | Method | Recall@5 All (n=12) | Recall@5 EN (n=8) | Recall@5 DE (n=4) |
|---|---|---:|---:|---:|
| `b_bm25_bgem3_page_practice` | BM25 (raw) | 33.3% (4/12) | 0.0% (0/8) | 100.0% (4/4) |
| `b_dense_bgem3_page_practice` | Dense (`bge-m3`) | 33.3% (4/12) | 37.5% (3/8) | 25.0% (1/4) |
| `b_hybrid_rrf_bgem3_page_practice` | Hybrid RRF (50/50) | 33.3% (4/12) | 12.5% (1/8) | 75.0% (3/4) |
| `b_bm25_stem_page_practice` | BM25 (DE/EN stem) | 25.0% (3/12) | 0.0% (0/8) | 75.0% (3/4) |
| `b_hybrid_w3070_bgem3_page_practice` | Hybrid RRF (30/70) | 25.0% (3/12) | 12.5% (1/8) | 50.0% (2/4) |
| `b_hybrid_rerank_bgem3_page_practice` | Hybrid RRF + `bge-reranker-v2-m3` | **41.7% (5/12)** | 25.0% (2/8) | 75.0% (3/4) |

**Key findings & misses:**
- Cross-encoder reranking (`BAAI/bge-reranker-v2-m3`, `max_length=512`, top-15) gave the highest overall Recall@5 (41.7%).
- Bilingual translation trap accounts for 4 of 7 misses (`p02`, `p04`, `p06`, `p10`): EN queries retrieve the non-binding English translation page instead of the binding German page in `gold_pages`.
- Off-by-1 page splits (`p07`, `p08`) caused by whole-page chunks — expected to improve with Sujay's multi-page `chunks_section.jsonl`.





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