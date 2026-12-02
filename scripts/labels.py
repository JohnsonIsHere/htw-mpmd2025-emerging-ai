"""Role D: human labelling, from answers.jsonl to labels_human.csv. Standard library only.

1) Make the sheet (one row per answer, everything side by side, variant hidden):
    uv run python scripts/labels.py sheet --runs runs/c_v1_gold_shared --out runs/c_v1_gold_shared

   Several runs mixed in one blind sheet (rows shuffled, a random sample of 30):
    uv run python scripts/labels.py sheet --runs runs/c_dev21_gold_flashlite31_* \
        --questions eval/dev/chang_hsuan_yang_dev.csv --sample 30 --out eval/judge/t1_human_vs_human

2) Open <out>/label_sheet.csv in Excel and fill the last three columns
    label, cited_page_supports_claim, note        (rules: eval/LABELLING_GUIDE.md)
   Save it as CSV UTF-8.

3) Read it back, check it against the guide and write labels_human.csv:
    uv run python scripts/labels.py collect --out runs/c_v1_gold_shared --by "Tales Thury Vieira Hauache"

The sheet shows an item number instead of the variant, so the person labelling does not know
which version wrote the answer. label_key.csv maps item -> run, qid, variant; do not open it while labelling.
"""
import argparse
import csv
import glob
import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LABELS = ["correct", "partial", "wrong", "refused_ok", "refused_wrong"]
NEEDS_NOTE = {"partial", "wrong", "refused_wrong"}
CITED_CHARS = 1500
SHEET_COLS = ["item", "type", "lang", "question", "gold_answer", "gold_section", "answer",
              "abstained", "cited_text", "invalid_citations", "label", "cited_page_supports_claim", "note"]


def read_jsonl(path):
    return [json.loads(line) for line in Path(path).read_text(encoding="utf-8").splitlines() if line.strip()]


def read_questions(path):
    """questions.jsonl (frozen 50, practice) or a team CSV draft (id, question, language, type, gold_answer, ...)."""
    path = Path(path)
    if path.suffix == ".jsonl":
        return {q["qid"]: q for q in read_jsonl(path)}
    out = {}
    for r in csv.DictReader(path.open(encoding="utf-8-sig")):
        if (r.get("question") or "").strip():
            out[r["id"]] = {"qid": r["id"], "question": r["question"], "lang": r.get("language", ""),
                            "type": r.get("type", ""), "gold_answer": r.get("gold_answer", ""),
                            "gold_section": f"{r.get('document', '')} {r.get('paragraph', '')}".strip()}
    return out


def read_chunks(path):
    if path is None:
        for p in (ROOT / "data/processed/chunks.jsonl", ROOT / "data/fixtures/page_chunks.jsonl"):
            if p.exists():
                path = p
                break
    if path is None:
        print("note: no chunk file found, cited_text will only show chunk ids "
              "(run scripts/make_page_chunks.py or pass --chunks)")
        return {}
    return {c["chunk_id"]: c for c in read_jsonl(path)}


def cited_text(ids, chunks):
    parts = []
    for cid in ids or []:
        c = chunks.get(cid)
        if c:
            where = f"{c['doc']} p{c['page']} {c.get('section', '')}".strip()
            parts.append(f"[{cid}] {where}\n{c['text'][:CITED_CHARS]}")
        else:
            parts.append(f"[{cid}] (text not available)")
    return "\n\n".join(parts) or "(no citation)"


def make_sheet(args):
    questions = read_questions(args.questions)
    chunks = read_chunks(args.chunks)
    run_dirs = sorted({Path(p) for pattern in args.runs for p in glob.glob(str(pattern))})
    if not run_dirs:
        sys.exit("no run folder matched --runs")

    rows = []
    for run in run_dirs:
        for a in read_jsonl(run / "answers.jsonl"):
            if a["qid"] not in questions:
                sys.exit(f"{run.name}: {a['qid']} is not in {Path(args.questions).name} "
                         f"(was the run made with the same question file?)")
            rows.append((run, a))

    rng = random.Random(args.seed)
    if args.sample:
        rows = stratified_sample(rows, questions, args.sample, rng)
    if len(run_dirs) > 1 or args.sample:
        rng.shuffle(rows)  # mix variants so neighbouring rows don't give the version away
    else:
        rows.sort(key=lambda r: r[1]["qid"])

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    sheet, key = out / "label_sheet.csv", out / "label_key.csv"
    if sheet.exists() and not args.force:
        sys.exit(f"{sheet} already exists (maybe with your labels). Use --force to overwrite.")

    with sheet.open("w", newline="", encoding="utf-8-sig") as fs, key.open("w", newline="", encoding="utf-8") as fk:
        ws, wk = csv.writer(fs), csv.writer(fk)
        ws.writerow(SHEET_COLS)
        wk.writerow(["item", "run", "qid", "variant"])
        for i, (run, a) in enumerate(rows, 1):
            q = questions[a["qid"]]
            item = f"i{i:03d}"
            ws.writerow([item, q.get("type", ""), q.get("lang", ""), q["question"], q["gold_answer"],
                         q.get("gold_section", ""), a.get("answer_for_student") or a.get("answer", ""),
                         "yes" if a.get("abstained") else "", cited_text(a.get("cited_chunk_ids"), chunks),
                         ", ".join(a.get("invalid_citations") or []), "", "", ""])
            wk.writerow([item, run.name, a["qid"], a.get("variant", "")])
    print(f"wrote {sheet} ({len(rows)} answers to label) and {key.name} (do not open while labelling)")


def stratified_sample(rows, questions, n, rng):
    """Keep the share of simple / tricky / no-answer items the same as in the full set."""
    by_type = {}
    for r in rows:
        by_type.setdefault(questions[r[1]["qid"]].get("type", ""), []).append(r)
    picked = []
    for t, group in sorted(by_type.items()):
        k = round(n * len(group) / len(rows))
        picked += rng.sample(group, min(k, len(group)))
    return picked[:n]


def collect(args):
    out = Path(args.out)
    sheet = list(csv.DictReader((out / "label_sheet.csv").open(encoding="utf-8-sig")))
    key = {r["item"]: r for r in csv.DictReader((out / "label_key.csv").open(encoding="utf-8"))}

    problems, rows = [], []
    for r in sheet:
        item = r["item"]
        label = (r["label"] or "").strip()
        sup = (r["cited_page_supports_claim"] or "").strip().lower()
        note = (r["note"] or "").strip()
        refused = label in ("refused_ok", "refused_wrong")
        if label not in LABELS:
            problems.append(f"{item}: label '{label}' is empty or not one of {LABELS}")
        if sup not in ("yes", "no", ""):
            problems.append(f"{item}: cited_page_supports_claim must be yes, no or empty")
        if label in LABELS and not refused and not sup:
            problems.append(f"{item}: an answer needs cited_page_supports_claim yes or no")
        if refused and sup:
            problems.append(f"{item}: a refusal leaves cited_page_supports_claim empty")
        if (label in NEEDS_NOTE or sup == "no") and not note:
            problems.append(f"{item}: '{label}' / supports '{sup}' needs a note")
        if r["type"] == "no-answer" and label in ("correct", "partial", "refused_wrong"):
            problems.append(f"{item}: a no-answer question is refused_ok or wrong")
        if r["type"] != "no-answer" and label == "refused_ok":
            problems.append(f"{item}: refused_ok is only for no-answer questions (use refused_wrong)")
        k = key[item]
        rows.append({"qid": k["qid"], "variant": k["variant"], "run": k["run"], "label": label,
                     "cited_page_supports_claim": sup, "note": note, "labelled_by": args.by})

    if problems:
        print(f"{len(problems)} problem(s), nothing written:")
        for p in problems:
            print("  ", p)
        sys.exit(1)
    path = out / args.file
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(sorted(rows, key=lambda r: (r["run"], r["qid"])))
    counts = {k: sum(r["label"] == k for r in rows) for k in LABELS}
    print(f"wrote {path}: {len(rows)} labels {counts}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("sheet", help="answers.jsonl -> label_sheet.csv + label_key.csv")
    s.add_argument("--runs", nargs="+", required=True, help="run folder(s); wildcards allowed")
    s.add_argument("--out", required=True, help="folder for the sheet and later the labels")
    s.add_argument("--questions", default=ROOT / "eval/questions.jsonl")
    s.add_argument("--chunks", type=Path)
    s.add_argument("--sample", type=int, help="label only a random sample of N answers")
    s.add_argument("--seed", type=int, default=42)
    s.add_argument("--force", action="store_true")
    c = sub.add_parser("collect", help="label_sheet.csv -> labels_human.csv")
    c.add_argument("--out", required=True)
    c.add_argument("--by", required=True, help="full name of the person who labelled")
    c.add_argument("--file", default="labels_human.csv")
    args = ap.parse_args()
    make_sheet(args) if args.cmd == "sheet" else collect(args)


if __name__ == "__main__":
    main()
