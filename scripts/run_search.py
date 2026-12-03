import argparse, json, re, urllib.request
from pathlib import Path
import numpy as np
import snowballstemmer
import yaml
from rank_bm25 import BM25Okapi

DE_STEM = snowballstemmer.stemmer("german")
EN_STEM = snowballstemmer.stemmer("english")

def tokenize(text: str) -> list[str]:
    words = re.findall(r"[a-zäöüß0-9]+", text.lower())
    tokens = list(words)
    tokens.extend(DE_STEM.stemWords(words))
    tokens.extend(EN_STEM.stemWords(words))
    return tokens

def embed_query(text: str, model: str = "bge-m3") -> np.ndarray:
    req = urllib.request.Request(
        "http://localhost:11434/api/embed",
        data=json.dumps({"model": model, "input": [text]}).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req) as resp:
        v = np.array(json.loads(resp.read().decode("utf-8"))["embeddings"][0], dtype=np.float32)
    return v / max(float(np.linalg.norm(v)), 1e-12)

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--chunks", required=True)
    p.add_argument("--questions", required=True)
    p.add_argument("--method", choices=["bm25", "dense", "dense_rerank", "hybrid_rrf", "hybrid_rrf_rerank"], required=True)
    p.add_argument("--exp", required=True)
    p.add_argument("--emb-tag", default="")
    p.add_argument("--model", default="bge-m3")
    p.add_argument("--reranker", default="BAAI/bge-reranker-v2-m3")
    p.add_argument("--rerank-k", type=int, default=15)
    p.add_argument("--w-bm25", type=float, default=0.5)
    p.add_argument("--w-dense", type=float, default=0.5)
    p.add_argument("--top-k", type=int, default=10)
    args = p.parse_args()

    chunks = [json.loads(l) for l in Path(args.chunks).read_text(encoding="utf-8").splitlines() if l.strip()]
    chunk_ids = [c["chunk_id"] for c in chunks]
    chunk_texts = {c["chunk_id"]: f"{c['doc']} {c.get('section', '')}\n{c['text']}" for c in chunks}
    questions = [json.loads(l) for l in Path(args.questions).read_text(encoding="utf-8").splitlines() if l.strip()]

    bm25 = BM25Okapi([tokenize(chunk_texts[cid]) for cid in chunk_ids]) if args.method not in ("dense", "dense_rerank") else None
    vecs = None
    if args.method != "bm25":
        vecs = np.load(f"data/processed/embeddings_{args.emb_tag}.npy")
        emb_ids = json.loads(Path(f"data/processed/embeddings_{args.emb_tag}.ids.json").read_text(encoding="utf-8"))
        assert emb_ids == chunk_ids, "Embeddings out of sync with chunks! Re-run build_embeddings.py."

    reranker = None
    if args.method in ("hybrid_rrf_rerank", "dense_rerank"):
        from sentence_transformers import CrossEncoder
        reranker = CrossEncoder(args.reranker, max_length=512)

    out_dir = Path("runs") / args.exp
    out_dir.mkdir(parents=True, exist_ok=True)
    rows = []

    for q in questions:
        query = q["question"]
        if args.method == "bm25":
            scores = bm25.get_scores(tokenize(query))
            order = np.argsort(scores)[::-1][: args.top_k]
            ranked = [(chunk_ids[i], float(scores[i])) for i in order]
        elif args.method == "dense":
            scores = vecs @ embed_query(query, args.model)
            order = np.argsort(scores)[::-1][: args.top_k]
            ranked = [(chunk_ids[i], float(scores[i])) for i in order]
        elif args.method == "dense_rerank":
            # Added by Chang Hsuan Yang (Role C), 3 Dec, on Lakshya Garg's runner: rerank the dense
            # top rerank_k directly with the same cross-encoder, so BM25 never enters the candidates
            # (BM25 is weak on English questions over German text). Same reranker settings as below.
            top_cids = [chunk_ids[i] for i in np.argsort(vecs @ embed_query(query, args.model))[::-1][: args.rerank_k]]
            ce_scores = reranker.predict([(query, chunk_texts[cid]) for cid in top_cids], batch_size=8)
            ranked = sorted(zip(top_cids, map(float, ce_scores)), key=lambda x: x[1], reverse=True)[: args.top_k]
        else:
            bm_order = np.argsort(bm25.get_scores(tokenize(query)))[::-1]
            de_order = np.argsort(vecs @ embed_query(query, args.model))[::-1]
            rrf = {}
            for rank, idx in enumerate(bm_order[:100], start=1):
                rrf[chunk_ids[idx]] = rrf.get(chunk_ids[idx], 0.0) + args.w_bm25 / (60 + rank)
            for rank, idx in enumerate(de_order[:100], start=1):
                rrf[chunk_ids[idx]] = rrf.get(chunk_ids[idx], 0.0) + args.w_dense / (60 + rank)
            candidates = sorted(rrf.items(), key=lambda x: x[1], reverse=True)

            if args.method == "hybrid_rrf":
                ranked = candidates[: args.top_k]
            else:
                top_cids = [cid for cid, _ in candidates[: args.rerank_k]]
                pairs = [(query, chunk_texts[cid]) for cid in top_cids]
                print(f"Reranking {q['qid']}...")
                ce_scores = reranker.predict(pairs, batch_size=8, show_progress_bar=True)
                ranked = sorted(
                    [(cid, float(sc)) for cid, sc in zip(top_cids, ce_scores)],
                    key=lambda x: x[1],
                    reverse=True,
                )[: args.top_k]

        rows.append({
            "qid": q["qid"],
            "query": query,
            "method": args.method,
            "ranked_chunk_ids": [cid for cid, _ in ranked],
            "scores": [round(sc, 6) for _, sc in ranked],
        })

    (out_dir / "retrieval.jsonl").write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n", encoding="utf-8")
    (out_dir / "config.yaml").write_text(yaml.safe_dump(vars(args), sort_keys=False), encoding="utf-8")
    print(f"Wrote {len(rows)} queries -> {out_dir}/retrieval.jsonl")

if __name__ == "__main__":
    main()