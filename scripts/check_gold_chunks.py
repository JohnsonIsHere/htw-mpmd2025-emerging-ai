"""Role D: check that every gold page has at least one chunk.

Gold mode in run_answers.py stops with a KeyError if a gold page has no chunk,
so run this every time Role A changes the chunk file.

    uv run python scripts/check_gold_chunks.py
    uv run python scripts/check_gold_chunks.py --chunks data/processed/chunks_section.jsonl
"""
import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--chunks", type=Path, default=ROOT / "data/processed/chunks.jsonl")
    ap.add_argument("--questions", type=Path, nargs="+",
                    default=[ROOT / "eval/questions.jsonl", ROOT / "eval/practice.jsonl"])
    args = ap.parse_args()

    have = set()
    for line in args.chunks.read_text(encoding="utf-8").splitlines():
        if line.strip():
            c = json.loads(line)
            # a chunk can span pages: count every page in `pages`, not only the first (`page`)
            have.update((c["doc"], int(pg)) for pg in c.get("pages") or [c["page"]])

    missing = 0
    for qfile in args.questions:
        for line in qfile.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            q = json.loads(line)
            for doc, page in q["gold_pages"]:
                if (doc, int(page)) not in have:
                    missing += 1
                    print(f"{q['qid']}: no chunk for {doc} page {page}")
    print(f"{args.chunks.name}: {len(have)} pages with chunks, "
          f"{missing} gold pages missing" + (" -> OK" if not missing else " -> tell Role A"))


if __name__ == "__main__":
    main()
