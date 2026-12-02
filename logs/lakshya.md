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