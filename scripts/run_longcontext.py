"""Role E: long-context baseline (variant LC). All documents in the prompt, no search.

Every question gets ALL chunks from chunks.jsonl as its passages, sorted by document and
page, and goes through the team's own answer step (src/answer, same prompt, refusal rule,
citation check and token/cost logging as Role C). The only difference from RAG is the
context, so Role D grades it like every other run.

1. Dry run (no answers, free): how many tokens are all documents?
    uv run python scripts/run_longcontext.py --dry-run --model gemini-3.8-flash

2. Real run on the shared model:
    uv run python scripts/run_longcontext.py --exp e_longcontext_gemini \
        --questions eval/questions.jsonl --prompt-variant V1 \
        --provider gemini --model gemini-3.8-flash --sleep 30 \
        --price-in <EUR per 1M input> --price-out <EUR per 1M output>

Free tier: one call sends the whole corpus (likely 100k+ tokens), so per-minute token limits
are hit fast. Use a long --sleep and try 2-3 questions first (--qids q01 q02).
For the business case use paid-tier prices in --price-in/--price-out, never the free tier's 0.

Output: runs/<exp>/answers.jsonl (variant "LC") and runs/<exp>/config.yaml
"""
import argparse
import json
import os
import sys
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

from answer.llm import PROVIDERS, LLMConfig, load_dotenv  # noqa: E402
from answer.pipeline import answer_question  # noqa: E402
from answer.prompts import PROMPT_VERSION, VARIANTS  # noqa: E402
from run_answers import TEAM_CSV, load_chunks, load_questions, summarize, write_config  # noqa: E402


def all_passages(chunks: dict, docs: list[str] | None) -> list[dict]:
    """Every chunk, in reading order (document, page, chunk id). Optionally only some documents."""
    keep = [c for c in chunks.values() if not docs or c["doc"] in docs]
    return sorted(keep, key=lambda c: (c["doc"], int(c["page"]), c["chunk_id"]))


def count_gemini_tokens(model: str, text: str) -> int:
    """Gemini's countTokens call: free, generates nothing. Needs GEMINI_API_KEY in .env."""
    key = os.environ.get("GEMINI_API_KEY")
    if not key:
        sys.exit("No GEMINI_API_KEY in .env: cannot count exact tokens (estimate shown above).")
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:countTokens?key={key}"
    body = json.dumps({"contents": [{"parts": [{"text": text}]}]}).encode("utf-8")
    req = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read())["totalTokens"]


def dry_run(passages: list[dict], model: str, exact: bool) -> None:
    text = "\n\n".join(f"[{p['chunk_id']}] {p['text']}" for p in passages)
    docs = sorted({p["doc"] for p in passages})
    print(f"documents: {len(docs)} ({', '.join(docs)})")
    print(f"chunks   : {len(passages)}")
    print(f"characters: {len(text):,}")
    print(f"estimate : ~{round(len(text) / 3.5):,} tokens (rough: ~3.5 characters per token)")
    if exact:
        n = count_gemini_tokens(model, text)
        print(f"exact    : {n:,} tokens for the documents on {model} "
              f"(the prompt instructions and the question add a few hundred more)")
    print("Compare with the model's context window. If it doesn't fit, that is a finding.")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--exp", help="run name, output goes to runs/<exp>/ (not needed for --dry-run)")
    ap.add_argument("--dry-run", action="store_true", help="only count the tokens of all documents")
    ap.add_argument("--no-exact", action="store_true", help="dry run: skip Gemini's countTokens call")
    ap.add_argument("--prompt-variant", choices=VARIANTS, default="V1",
                    help="answer instructions to reuse; use the same one as the RAG run you compare with")
    ap.add_argument("--questions", type=Path, default=TEAM_CSV)
    ap.add_argument("--qids", nargs="*", help="only these qids")
    ap.add_argument("--chunks", type=Path, default=None,
                    help="default: data/processed/chunks.jsonl, else data/fixtures/page_chunks.jsonl")
    ap.add_argument("--docs", nargs="*", help="only these documents (default: all in the chunk file)")
    ap.add_argument("--t", type=float, default=0.75, help="V1T confidence target (if V1T is reused)")
    ap.add_argument("--provider", choices=sorted(PROVIDERS), default="mock")
    ap.add_argument("--model", default="mock")
    ap.add_argument("--base-url")
    ap.add_argument("--temperature", type=float, default=0.0)
    ap.add_argument("--max-tokens", type=int, default=400)
    ap.add_argument("--price-in", type=float, default=0.0, help="EUR per 1M input tokens")
    ap.add_argument("--price-out", type=float, default=0.0, help="EUR per 1M output tokens")
    ap.add_argument("--sleep", type=float, default=0.0, help="seconds between calls (free-tier limits)")
    args = ap.parse_args()

    load_dotenv(str(ROOT / ".env"))
    chunks_path = args.chunks or next(
        p for p in [ROOT / "data/processed/chunks.jsonl", ROOT / "data/fixtures/page_chunks.jsonl"] if p.exists())
    passages = all_passages(load_chunks(chunks_path), args.docs)
    print(f"chunk file: {chunks_path.relative_to(ROOT)}")

    if args.dry_run:
        dry_run(passages, args.model, exact=not args.no_exact)
        return
    if not args.exp:
        sys.exit("--exp is required for a real run, e.g. --exp e_longcontext_gemini")

    questions = load_questions(args.questions)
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
            rec = answer_question(q, passages, args.prompt_variant, cfg, t=args.t, top_score=None)
            rec["variant"] = "LC"
            rec["type"] = q.get("type", "")
            out.write(json.dumps(rec, ensure_ascii=False) + "\n")
            records.append(rec)
            flag = "REFUSED" if rec["abstained"] else f"cites {len(rec['cited_chunk_ids'])}"
            print(f"[{i}/{len(questions)}] {q['qid']:<12} {rec['type']:<9} {flag}  tokens_in {rec['tokens_in']:,}")
            if args.sleep and i < len(questions):
                time.sleep(args.sleep)

    settings = {k: (str(v.resolve().relative_to(ROOT)) if isinstance(v, Path) else v)
                for k, v in vars(args).items()}
    settings.update(variant="LC", prompt_version=PROMPT_VERSION,
                    chunks_used=str(chunks_path.relative_to(ROOT)), n_passages=len(passages),
                    n_questions=len(records), run_at=datetime.now(timezone.utc).isoformat(timespec="seconds"))
    write_config(out_dir / "config.yaml", settings)
    summarize(records)
    print(f"saved runs/{args.exp}/answers.jsonl and config.yaml")


if __name__ == "__main__":
    main()
