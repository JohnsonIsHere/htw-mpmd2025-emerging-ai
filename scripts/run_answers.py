"""Run the answer step for a set of questions and save a run folder.

Gold mode (test the answer step alone, retrieval is perfect by construction):
    python3 scripts/run_answers.py --mode gold --variant V1 \
        --provider ollama --model llama3.1:8b --exp c_v1_gold_llama

Confidence target (V1T, t = 0.75 -> a wrong answer costs 3 points):
    python3 scripts/run_answers.py --mode gold --variant V1T --t 0.75 \
        --provider ollama --model llama3.1:8b --exp c_v1t_gold_llama

Retrieval mode (once Role B writes runs/<exp>/retrieval.jsonl):
    python3 scripts/run_answers.py --mode retrieval --retrieval runs/b_hybrid/retrieval.jsonl \
        --variant V1 --provider gemini --model <model id> --sleep 4 --exp c_v1_hybrid

Long-context baseline (Role E: ALL chunks in the prompt, no search). Same answer
instructions as --variant, but the record is tagged variant "LC" so Role D grades it
like every other run. Use whole-page chunks so nothing is cut:
    python3 scripts/run_answers.py --mode longcontext --variant V1 \
        --chunks data/fixtures/page_chunks.jsonl \
        --provider gemini --model gemini-3.1-flash-lite --sleep 60 \
        --exp e_dev21_longcontext_flashlite31
Add --estimate-only first: prints the prompt size and expected cost, calls no model.

Variants: CB (closed-book), V0, V1, V1T, V2 - see src/answer/prompts.py

Output: runs/<exp>/answers.jsonl and runs/<exp>/config.yaml
"""
import argparse
import csv
import json
import random
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from answer.llm import PROVIDERS, LLMConfig, load_dotenv  # noqa: E402
from answer.pipeline import answer_question  # noqa: E402
from answer.prompts import PROMPT_VERSION, VARIANTS  # noqa: E402

TEAM_CSV = ROOT / "document" / "3.4 Emerging Technology Project Documents - Questions.csv"


def load_questions(path: Path) -> list[dict]:
    """questions.jsonl (Role D) if given, else the team CSV with temporary qids.

    Temporary qid = <author slug>-<nn>, numbered per author in sheet order
    (e.g. "Chang Hsuan Yang" -> chang-hsuan-yang-01). Role D's frozen qids
    replace these later.
    """
    if path.suffix == ".jsonl":
        return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    questions, counter = [], {}
    with path.open(encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            if not (row.get("question") or "").strip():
                continue
            name = (row.get("author") or "unknown").strip().lower()
            author = re.sub(r"[^a-z0-9]+", "-", name).strip("-") or "unknown"
            counter[author] = counter.get(author, 0) + 1
            questions.append({
                "qid": row.get("id") or f"{author}-{counter[author]:02d}",
                "question": row["question"].strip(),
                "lang": (row.get("language") or "en").strip(),
                "type": (row.get("type") or "").strip(),
                "author": author,
            })
    return questions


def load_chunks(path: Path) -> dict[str, dict]:
    chunks = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            c = json.loads(line)
            chunks[c["chunk_id"]] = c
    return chunks


def chunk_pages(c: dict) -> set[tuple[str, int]]:
    """Every (doc, page) a chunk covers. Role A's chunks can span pages and list them all in
    `pages`; `page` is only the first one. Older chunk files have no `pages` field."""
    return {(c["doc"], int(p)) for p in c.get("pages") or [c["page"]]}


def gold_passages(qid, gold, chunks, n_distractors, rng):
    """All chunks on the gold pages for qid, plus optional random distractor chunks, shuffled.

    Gold references are pages (doc, page), not chunk ids, so they stay valid
    whatever way Role A cuts the pages into chunks.
    """
    wanted = {(doc, int(page)) for doc, page in gold[qid]}
    ids = [cid for cid, c in chunks.items() if chunk_pages(c) & wanted]
    found = set().union(*(chunk_pages(chunks[i]) for i in ids)) & wanted
    if found != wanted:
        raise KeyError(f"{qid}: no chunks for gold pages {sorted(wanted - found)}")
    pool = [c for c in chunks if c not in ids]
    ids += rng.sample(pool, n_distractors)
    rng.shuffle(ids)
    return [chunks[i] for i in ids], None


def retrieved_passages(qid, retrieval, chunks, top_k):
    r = retrieval[qid]
    ids = r["ranked_chunk_ids"][:top_k]
    scores = r.get("scores") or []
    return [chunks[i] for i in ids], (max(scores[:top_k]) if scores else None)


def all_passages(chunks, docs=None):
    """Long-context baseline: every chunk (optionally only some documents), in reading order."""
    picked = [c for c in chunks.values() if not docs or c["doc"] in docs]
    picked.sort(key=lambda c: (c["doc"], int(c["page"]), c["chunk_id"]))
    if not picked:
        raise SystemExit("longcontext: no chunks left after --docs filter")
    return picked


def write_config(path: Path, settings: dict) -> None:
    """Flat key: value YAML, written by hand so no yaml package is needed."""
    lines = [f"{k}: {json.dumps(v, ensure_ascii=False)}" for k, v in settings.items()]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--exp", required=True, help="run name, output goes to runs/<exp>/")
    ap.add_argument("--mode", choices=["gold", "retrieval", "longcontext"], default="gold")
    ap.add_argument("--docs", nargs="*", help="longcontext: only these doc ids (default: all)")
    ap.add_argument("--estimate-only", action="store_true",
                    help="longcontext: print prompt size and expected cost, call no model")
    ap.add_argument("--variant", choices=VARIANTS, default="V1")
    ap.add_argument("--questions", type=Path, default=TEAM_CSV)
    ap.add_argument("--qids", nargs="*", help="only these qids")
    ap.add_argument("--chunks", type=Path, default=None,
                    help="default: data/processed/chunks.jsonl, else data/fixtures/page_chunks.jsonl")
    ap.add_argument("--gold", type=Path, default=ROOT / "eval" / "drafts" / "gold_pages_chang_hsuan_yang.json")
    ap.add_argument("--distractors", type=int, default=0, help="gold mode: extra random pages")
    ap.add_argument("--retrieval", type=Path, help="retrieval mode: Role B's retrieval.jsonl")
    ap.add_argument("--top-k", type=int, default=5)
    ap.add_argument("--t", type=float, default=0.75,
                    help="V1T confidence target; wrong answer costs t/(1-t) points")
    ap.add_argument("--provider", choices=sorted(PROVIDERS), default="mock")
    ap.add_argument("--model", default="mock")
    ap.add_argument("--base-url")
    ap.add_argument("--temperature", type=float, default=0.0)
    ap.add_argument("--max-tokens", type=int, default=400)
    ap.add_argument("--price-in", type=float, default=0.0, help="EUR per 1M input tokens")
    ap.add_argument("--price-out", type=float, default=0.0, help="EUR per 1M output tokens")
    ap.add_argument("--sleep", type=float, default=0.0, help="seconds between calls (free-tier limits)")
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()
    if args.mode == "longcontext" and args.variant == "CB":
        ap.error("--mode longcontext needs the documents, but CB (closed-book) drops all passages; use V0, V1, V1D, V1T or V2")

    load_dotenv(str(ROOT / ".env"))
    chunks_path = args.chunks or next(
        p for p in [ROOT / "data/processed/chunks.jsonl", ROOT / "data/fixtures/page_chunks.jsonl"] if p.exists())
    chunks = load_chunks(chunks_path)
    questions = load_questions(args.questions)
    rng = random.Random(args.seed)

    if args.mode == "gold":
        # gold pages from the questions themselves (questions.jsonl has "gold_pages"),
        # else from a separate gold-pages file (drafts and dev sets)
        gold = {q["qid"]: q["gold_pages"] for q in questions if q.get("gold_pages")}
        if not gold:
            gold = json.loads(args.gold.read_text(encoding="utf-8"))
        questions = [q for q in questions if q["qid"] in gold]
    elif args.mode == "longcontext":
        # gold pages are NOT given to the model; they only pick the same question set
        # as Role C's gold-mode runs, so the comparison is like for like
        gold = {q["qid"]: q["gold_pages"] for q in questions if q.get("gold_pages")}
        if not gold and args.gold.exists():
            gold = json.loads(args.gold.read_text(encoding="utf-8"))
        if gold:
            questions = [q for q in questions if q["qid"] in gold]
        lc_passages = all_passages(chunks, args.docs)
        lc_chars = sum(len(c.get("text", "")) for c in lc_passages)
        est_in = lc_chars / 4  # rough: ~4 characters per token; real count comes from the API
        print(f"longcontext: {len(lc_passages)} chunks from {len({c['doc'] for c in lc_passages})} documents, "
              f"{lc_chars:,} characters, ~{est_in:,.0f} input tokens per question (rough)")
        if args.estimate_only:
            n = len(questions) if not args.qids else len(set(args.qids))
            eur = n * est_in * args.price_in / 1e6
            print(f"{n} questions -> ~{n * est_in:,.0f} input tokens, ~EUR {eur:.4f} at --price-in {args.price_in}")
            return
    else:
        retrieval = {}
        for line in args.retrieval.read_text(encoding="utf-8").splitlines():
            if line.strip():
                r = json.loads(line)
                retrieval[r["qid"]] = r
        questions = [q for q in questions if q["qid"] in retrieval]
    if args.qids:
        questions = [q for q in questions if q["qid"] in set(args.qids)]

    cfg = LLMConfig(provider=args.provider, model=args.model, temperature=args.temperature,
                    max_tokens=args.max_tokens, base_url=args.base_url,
                    price_in_eur_per_m=args.price_in, price_out_eur_per_m=args.price_out,
                    cache_dir=str(ROOT / ".cache" / "llm"))

    out_dir = ROOT / "runs" / args.exp
    out_dir.mkdir(parents=True, exist_ok=True)
    records = []
    with (out_dir / "answers.jsonl").open("w", encoding="utf-8") as out:
        for i, q in enumerate(questions, 1):
            if args.mode == "gold":
                passages, top = gold_passages(q["qid"], gold, chunks, args.distractors, rng)
            elif args.mode == "longcontext":
                passages, top = lc_passages, None
            else:
                passages, top = retrieved_passages(q["qid"], retrieval, chunks, args.top_k)
            rec = answer_question(q, passages, args.variant, cfg, t=args.t, top_score=top)
            if args.mode == "longcontext":
                rec["prompt_variant"] = args.variant  # which instructions were used
                rec["variant"] = "LC"                 # HANDOVERS.md section 4
                rec["passage_ids"] = "ALL"            # keeps answers.jsonl small
            rec["type"] = q.get("type", "")
            out.write(json.dumps(rec, ensure_ascii=False) + "\n")
            records.append(rec)
            flag = "REFUSED" if rec["abstained"] else f"cites {len(rec['cited_chunk_ids'])}"
            print(f"[{i}/{len(questions)}] {q['qid']:<12} {rec['type']:<9} {flag}")
            if args.sleep and i < len(questions):
                time.sleep(args.sleep)

    def rel(v):  # repo-relative paths, so the config works on every teammate's machine
        if not isinstance(v, Path):
            return v
        try:
            return str(v.resolve().relative_to(ROOT))
        except ValueError:
            return str(v)

    settings = {k: rel(v) for k, v in vars(args).items()}
    settings["prompt_version"] = PROMPT_VERSION
    if args.mode == "longcontext":
        settings.update(lc_prompt_variant=args.variant, lc_n_passages=len(lc_passages),
                        lc_docs=sorted({c["doc"] for c in lc_passages}))
    settings.update(chunks_used=rel(chunks_path), n_questions=len(records),
                    run_at=datetime.now(timezone.utc).isoformat(timespec="seconds"))
    write_config(out_dir / "config.yaml", settings)
    summarize(records)
    print(f"saved runs/{args.exp}/answers.jsonl and config.yaml")


def summarize(records):
    """Quick self-check only. Correctness is judged by Role D, not here."""
    no_ans = [r for r in records if r["type"] == "no-answer"]
    ans = [r for r in records if r["type"] != "no-answer"]
    print("\n--- summary (not a score) ---")
    if no_ans:
        print(f"refused on no-answer questions : {sum(r['abstained'] for r in no_ans)}/{len(no_ans)}")
    if ans:
        print(f"refused on answerable questions: {sum(r['abstained'] for r in ans)}/{len(ans)}")
        print(f"answers without any citation   : {sum(not r['abstained'] and not r['cited_chunk_ids'] for r in ans)}")
    print(f"answers citing unseen passages : {sum(bool(r['invalid_citations']) for r in records)}")
    cond = [r for r in records if r.get("conditional")]
    if cond:
        print(f"'it depends' answers           : {len(cond)} ({sum(r['quoted'] for r in cond)} with a quote): "
              + ", ".join(r["qid"] for r in cond))
    conf = [r["confidence"] for r in records if r.get("confidence") is not None]
    if conf:
        print(f"stated confidence (V1T)        : {len(conf)}/{len(records)} parsed, mean {sum(conf) / len(conf):.2f}")
    print(f"tokens in/out                  : {sum(r['tokens_in'] for r in records)}/"
          f"{sum(r['tokens_out'] for r in records)}, cost EUR {sum(r['cost_eur'] for r in records):.4f}")


if __name__ == "__main__":
    main()