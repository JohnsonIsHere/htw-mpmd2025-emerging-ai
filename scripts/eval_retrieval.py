import argparse, json
from pathlib import Path

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--chunks", required=True)
    p.add_argument("--questions", required=True)
    p.add_argument("--retrieval", required=True)
    p.add_argument("--k", type=int, default=5)
    args = p.parse_args()

    chunk_map = {}
    chunk_docs = set()
    for l in Path(args.chunks).read_text(encoding="utf-8").splitlines():
        if not l.strip():
            continue
        c = json.loads(l)
        doc = c["doc"]
        chunk_docs.add(doc)
        pages = c.get("pages", [c["page"]])
        chunk_map[c["chunk_id"]] = {(doc, int(pg)) for pg in pages}

    questions = {
        q["qid"]: q
        for q in (json.loads(l) for l in Path(args.questions).read_text(encoding="utf-8").splitlines() if l.strip())
    }
    results = [json.loads(l) for l in Path(args.retrieval).read_text(encoding="utf-8").splitlines() if l.strip()]

    stats = {"all": [0, 0], "en": [0, 0], "de": [0, 0]}
    misses = []
    missing_docs = set()

    for r in results:
        q = questions[r["qid"]]
        if q.get("type") == "no-answer":
            continue
        gold = {(doc, int(pg)) for doc, pg in q["gold_pages"]}
        for doc, _ in gold:
            if doc not in chunk_docs:
                missing_docs.add(doc)

        top_pages = set()
        for cid in r["ranked_chunk_ids"][: args.k]:
            top_pages.update(chunk_map.get(cid, set()))

        hit = int(bool(gold & top_pages))
        lang = q.get("lang", "en")
        for key in ("all", lang):
            if key in stats:
                stats[key][0] += hit
                stats[key][1] += 1
        if not hit:
            misses.append((r["qid"], lang, q["question"], sorted(gold)))

    print(f"=== {args.retrieval} ===")
    if missing_docs:
        print(f"  WARNING: chunk file is missing docs referenced in gold_pages: {sorted(missing_docs)}")
    for key, (hits, total) in stats.items():
        pct = (100 * hits / total) if total else 0.0
        print(f"  Recall@{args.k} [{key}]: {hits}/{total} ({pct:.1f}%)")
    print(f"  Misses ({len(misses)}): {[m[0] for m in misses[:10]]}")

if __name__ == "__main__":
    main()